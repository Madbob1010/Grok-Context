import pandas as pd
import os
import pytz
from datetime import datetime, timedelta
import time
import logging
from pathlib import Path
import json
from tqdm import tqdm
from tenacity import retry, stop_after_attempt, wait_exponential
import MetaTrader5 as mt5
from talib import MACD
import math

# Setup logging
def setup_logging(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(f'{log_dir}/crypto_bridge.log', mode='a'),
            logging.StreamHandler()
        ]
    )

# Load configuration
def load_config():
    config_path = Path(r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\config.json')
    default_config = {
        'log_dir': r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\log',
        'output_dir': r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\live_data',
        'timezone': 'America/Halifax'
    }
    if config_path.exists():
        try:
            with config_path.open('r') as f:
                config = json.load(f)
                default_config.update(config)
                logging.info(f'Loaded config from {config_path}')
        except Exception as e:
            logging.warning(f'Error loading config: {e}. Using default config.')
    else:
        logging.info(f'No config file found at {config_path}. Using default config.')
    return default_config

# Get valid MT5 symbols
def get_valid_symbols():
    try:
        symbols = mt5.symbols_get()
        if not symbols:
            logging.error(f"Failed to fetch MT5 symbols: {mt5.last_error()}")
            return set()
        valid_symbols = {s.name for s in symbols}  # Include all symbols
        logging.info(f"Valid MT5 symbols fetched: {len(valid_symbols)} symbols")
        logging.debug(f"All available symbols: {', '.join(sorted(list(valid_symbols))[:10])}...")
        return valid_symbols
    except Exception as e:
        logging.error(f'Error fetching MT5 symbols: {e}')
        return set()

# Valid intervals for MT5
VALID_INTERVALS = ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d', '3d', '1w', '1M']

def get_interval_seconds(interval):
    if interval not in VALID_INTERVALS:
        raise ValueError(f"Unsupported interval: {interval}. Valid intervals: {', '.join(VALID_INTERVALS)}")
    unit = interval[-1]
    value = int(interval[:-1])
    if unit == 'm':
        return value * 60
    elif unit == 'h':
        return value * 3600
    elif unit == 'd':
        return value * 86400
    elif unit == 'w':
        return value * 7 * 86400
    elif unit == 'M':
        return value * 30 * 86400
    else:
        raise ValueError(f"Unsupported interval unit: {unit}")

def align_to_next_interval(interval):
    now = datetime.now(pytz.UTC)
    interval_seconds = get_interval_seconds(interval)
    elapsed = now.timestamp() % interval_seconds
    return interval_seconds - elapsed if elapsed != 0 else 0

# Validate OHLC data
def validate_data(df):
    if df.empty:
        logging.warning("Empty dataframe received.")
        return False
    if df[['Open', 'High', 'Low', 'Close', 'Tick Volume']].isnull().any().any():
        logging.error("Data contains NaN values.")
        return False
    if (df[['Open', 'High', 'Low', 'Close']] <= 0).any().any():
        logging.error("Data contains invalid (negative or zero) prices.")
        return False
    if df['DateTime'].duplicated().any():
        logging.error("Duplicate timestamps detected in data.")
        return False
    if (df['High'] < df['Low']).any() or \
       (df['Close'] > df['High']).any() or \
       (df['Close'] < df['Low']).any():
        logging.error("Invalid OHLC data: High < Low or Close outside High/Low.")
        return False
    return True

# Fetch historical data from MT5 (for preload)
def fetch_mt5_historical(broker_symbol, interval, start_time, end_time):
    timeframe_map = {
        '1m': mt5.TIMEFRAME_M1,
        '3m': mt5.TIMEFRAME_M3,
        '5m': mt5.TIMEFRAME_M5,
        '15m': mt5.TIMEFRAME_M15,
        '30m': mt5.TIMEFRAME_M30,
        '1h': mt5.TIMEFRAME_H1,
        '2h': mt5.TIMEFRAME_H2,
        '4h': mt5.TIMEFRAME_H4,
        '6h': mt5.TIMEFRAME_H6,
        '8h': mt5.TIMEFRAME_H8,
        '12h': mt5.TIMEFRAME_H12,
        '1d': mt5.TIMEFRAME_D1,
        '3d': mt5.TIMEFRAME_D1,
        '1w': mt5.TIMEFRAME_W1,
        '1M': mt5.TIMEFRAME_MN1
    }
    timeframe = timeframe_map.get(interval, mt5.TIMEFRAME_M1)
    if not mt5.symbol_select(broker_symbol, True):
        logging.error(f"Failed to select symbol {broker_symbol} in Market Watch: {mt5.last_error()}")
        return None
    rates = mt5.copy_rates_range(broker_symbol, timeframe, start_time, end_time)
    if rates is None or len(rates) == 0:
        logging.error(f"Failed to fetch historical rates for {broker_symbol}: {mt5.last_error()}")
        return None
    tick = mt5.symbol_info_tick(broker_symbol)
    if tick is None:
        logging.error(f"Failed to fetch tick for {broker_symbol}: {mt5.last_error()}")
        return None
    df = pd.DataFrame(rates)
    df['DateTime'] = pd.to_datetime(df['time'], unit='s').dt.tz_localize('UTC').dt.tz_convert(LOCAL_TZ).dt.strftime('%Y.%m.%d %H:%M:%S')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'tick_volume': 'Tick Volume'})
    df['Real Volume'] = 0
    df['Spread'] = tick.ask - tick.bid  # Approximate spread for historical data
    df = df[['DateTime', 'Open', 'High', 'Low', 'Close', 'Tick Volume', 'Real Volume', 'Spread']]
    if not validate_data(df):
        logging.error(f"Validation failed for {broker_symbol} MT5 historical data.")
        return None
    logging.info(f"Fetched {len(df)} historical rows for {broker_symbol} from MT5: {start_time} to {end_time}")
    return df

# Fetch latest data from MT5 (for live mode)
def fetch_mt5_latest(broker_symbol, interval, last_timestamp=None):
    timeframe_map = {
        '1m': mt5.TIMEFRAME_M1,
        '3m': mt5.TIMEFRAME_M3,
        '5m': mt5.TIMEFRAME_M5,
        '15m': mt5.TIMEFRAME_M15,
        '30m': mt5.TIMEFRAME_M30,
        '1h': mt5.TIMEFRAME_H1,
        '2h': mt5.TIMEFRAME_H2,
        '4h': mt5.TIMEFRAME_H4,
        '6h': mt5.TIMEFRAME_H6,
        '8h': mt5.TIMEFRAME_H8,
        '12h': mt5.TIMEFRAME_H12,
        '1d': mt5.TIMEFRAME_D1,
        '3d': mt5.TIMEFRAME_D1,
        '1w': mt5.TIMEFRAME_W1,
        '1M': mt5.TIMEFRAME_MN1
    }
    timeframe = timeframe_map.get(interval, mt5.TIMEFRAME_M1)
    if not mt5.symbol_select(broker_symbol, True):
        logging.error(f"Failed to select symbol {broker_symbol} in Market Watch: {mt5.last_error()}")
        return None
    rates = mt5.copy_rates_from_pos(broker_symbol, timeframe, 0, 1)  # Get the latest bar
    if rates is None or len(rates) == 0:
        logging.error(f"Failed to fetch latest rates for {broker_symbol}: {mt5.last_error()}")
        return None
    tick = mt5.symbol_info_tick(broker_symbol)
    if tick is None:
        logging.error(f"Failed to fetch tick for {broker_symbol}: {mt5.last_error()}")
        return None
    df = pd.DataFrame(rates)
    df['DateTime'] = pd.to_datetime(df['time'], unit='s').dt.tz_localize('UTC').dt.tz_convert(LOCAL_TZ).dt.strftime('%Y.%m.%d %H:%M:%S')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'tick_volume': 'Tick Volume'})
    df['Real Volume'] = 0
    df['Spread'] = tick.ask - tick.bid
    df = df[['DateTime', 'Open', 'High', 'Low', 'Close', 'Tick Volume', 'Real Volume', 'Spread']]
    if last_timestamp and df['DateTime'].iloc[-1] <= last_timestamp:
        return None  # No new data
    if not validate_data(df):
        logging.error(f"Validation failed for {broker_symbol} MT5 data.")
        return None
    logging.info(f"Fetched latest MT5 data for {broker_symbol}: {df['DateTime'].iloc[-1]}, Close={df['Close'].iloc[-1]}, Spread={df['Spread'].iloc[-1]}")
    return df

# Generate trading signal using MACD
def generate_signal(df):
    macd, signal_line, _ = MACD(df['Close'])
    signal = 'buy' if macd.iloc[-1] > signal_line.iloc[-1] else 'sell'
    return signal, df['Close'].iloc[-1], 0.1  # Adjusted qty for larger lot size

# Align and validate signal with MT5 broker
def align_and_validate(symbol, signal, qty, trigger_price):
    if not mt5.symbol_select(symbol, True):
        logging.error(f"Broker symbol {symbol} not available: {mt5.last_error()}")
        return None
    broker_info = mt5.symbol_info(symbol)
    if not broker_info:
        logging.error(f"Failed to get info for {symbol}: {mt5.last_error()}")
        return None
    logging.info(f"Broker symbol {symbol} selected. Contract size: {broker_info.trade_contract_size}, Volume step: {broker_info.volume_step}, Volume min: {broker_info.volume_min}")
    broker_price = mt5.symbol_info_tick(symbol).ask if signal == 'buy' else mt5.symbol_info_tick(symbol).bid
    contract_size = broker_info.trade_contract_size
    volume_step = broker_info.volume_step
    volume_min = broker_info.volume_min
    # Calculate lots, ensuring at least volume_min
    lots = round(qty / contract_size / volume_step) * volume_step
    lots = max(lots, volume_min)  # Enforce minimum lot size
    if not (broker_info.volume_min <= lots <= broker_info.volume_max):
        logging.error(f"Invalid lots: {lots} (min: {broker_info.volume_min}, max: {broker_info.volume_max})")
        return None
    price_rounded = round(broker_price, broker_info.digits)
    logging.info(f"Validated order: Symbol={symbol}, Signal={signal}, Lots={lots}, Price={price_rounded}")
    return {
        'symbol': symbol,
        'type': mt5.ORDER_TYPE_BUY if signal == 'buy' else mt5.ORDER_TYPE_SELL,
        'volume': lots,
        'price': price_rounded,
        'sl': price_rounded * (0.99 if signal == 'buy' else 1.01),  # 1% SL
        'tp': price_rounded * (1.02 if signal == 'buy' else 0.98)   # 2% TP
    }

# Send MT5 order
def send_mt5_order(order_params):
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": order_params['symbol'],
        "volume": order_params['volume'],
        "type": order_params['type'],
        "price": order_params['price'],
        "sl": order_params['sl'],
        "tp": order_params['tp'],
        "deviation": 10,
        "magic": 123456,
        "comment": "Cross-Provider Trade",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC
    }
    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        logging.error(f"Order failed: {result.comment}, MT5 error: {mt5.last_error()}")
        return False
    logging.info(f"Order placed: {result.order}, Symbol: {order_params['symbol']}, Volume: {order_params['volume']}, Price: {order_params['price']}")
    return True

# Save trading parameters
def save_trading_parameters(symbol, interval, output_dir):
    params_path = Path(output_dir) / f'{symbol}_{interval}_params.json'
    trading_params = {
        'symbol': symbol,
        'best_parameters': {
            'MACD': {'fast': 12, 'slow': 26, 'signal': 9}
        },
        'best_return': 0.0,
        'plot_filepath': f'data/plots/backtest_{symbol}_{interval}.html'
    }
    try:
        with params_path.open('w') as f:
            json.dump(trading_params, f, indent=4)
        logging.info(f'Saved trading parameters to {params_path}')
    except Exception as e:
        logging.error(f'Error saving trading parameters for {symbol}: {e}')

if __name__ == '__main__':
    # Load config and setup
    config = load_config()
    log_dir = config['log_dir']
    output_dir = config['output_dir']
    LOCAL_TZ = pytz.timezone(config['timezone'])
    setup_logging(log_dir)

    # Initialize MT5
    if not mt5.initialize():
        logging.error("MT5 initialization failed")
        exit()
    logging.info("MT5 connected")

    # Get user input
    print('Configure Cross-Provider Trading Settings:')
    symbol_input = input('Enter MT5 symbol(s) (e.g., BTCUSD, ETHUSD, XRPUSD; comma-separated or single): ')
    valid_symbols = get_valid_symbols()
    symbols = [s.strip() for s in symbol_input.split(',')]
    symbols = [s for s in symbols if s in valid_symbols]
    if not symbols:
        all_symbols = valid_symbols  # Use valid_symbols as all_symbols
        print(f'Invalid or non-trading symbol selection. Valid MT5 symbols include: {", ".join(sorted(list(valid_symbols))[:5])}...')
        print(f'All available symbols include: {", ".join(sorted(list(all_symbols))[:5])}...')
        print('Ensure the symbol is in MT5 Market Watch (right-click Market Watch > Show All).')
        logging.error(f'Invalid or non-trading symbol selection. Input: {symbol_input}, Valid symbols: {", ".join(sorted(list(valid_symbols))[:5])}..., All symbols: {", ".join(sorted(list(all_symbols))[:5])}...')
        mt5.shutdown()
        exit()
    interval = input('Interval (e.g., 1m, 5m, 1h, 1d): ')
    if interval not in VALID_INTERVALS:
        print(f'Error: Unsupported interval: {interval}. Valid intervals: {", ".join(VALID_INTERVALS)}')
        logging.error(f'Invalid interval: {interval}')
        mt5.shutdown()
        exit()
    try:
        update_sec = get_interval_seconds(interval)
    except ValueError as e:
        print(f'Error: {e}')
        logging.error(f'Invalid interval: {e}')
        mt5.shutdown()
        exit()
    preload_days = int(input('Preload days of historical data (0 to skip): '))
    os.makedirs(output_dir, exist_ok=True)
    last_timestamps = {}
    last_prices = {}
    data_buffers = {symbol: [] for symbol in symbols}
    flush_interval = 1

    # Preload historical data from MT5
    for symbol in tqdm(symbols, desc='Preloading symbols'):
        csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
        if os.path.exists(csv_path):
            os.remove(csv_path)
            logging.info(f'Wiped existing {csv_path}')
        if preload_days > 0:
            end_time = datetime.now(pytz.UTC).replace(second=0, microsecond=0)
            start_time = end_time - timedelta(days=preload_days)
            logging.info(f'Preloading {preload_days} days for {symbol} from MT5: {start_time} to {end_time}')
            df = fetch_mt5_historical(symbol, interval, start_time, end_time)
            if df is not None:
                df = df[df['DateTime'] < end_time.astimezone(LOCAL_TZ).strftime('%Y.%m.%d %H:%M:%S')]
                if not df.empty:
                    df.to_csv(csv_path, index=False, sep=';')
                    save_trading_parameters(symbol, interval, output_dir)
                    last_timestamps[symbol] = df['DateTime'].iloc[-1]
                    last_prices[symbol] = df['Close'].iloc[-1]
                    logging.info(f'Preloaded {len(df)} rows from MT5 to {csv_path}')
                else:
                    logging.warning(f'No valid historical data after filtering for {symbol}.')
            else:
                print(f'Failed to preload data for {symbol} from MT5.')
                logging.error(f'Failed to preload data for {symbol} from MT5')
        else:
            last_timestamps[symbol] = None
            last_prices[symbol] = None

    # Live trading loop: Use MT5 for latest data
    logging.info(f'Starting live mode for {", ".join(symbols)} at {interval}, updating every {update_sec}s from MT5')
    print(f'Live mode: Fetching {interval} data from MT5 every {update_sec}s, executing on MT5. CSVs in {output_dir}. Press Ctrl+C to stop.')
    
    initial_sleep = align_to_next_interval(interval)
    if initial_sleep > 0:
        print(f'Aligning to next {interval} boundary, waiting {initial_sleep:.2f} seconds...')
        time.sleep(initial_sleep)
    
    iteration = 0
    while True:
        try:
            iteration += 1
            with tqdm(total=len(symbols), desc=f'Live mode iteration {iteration}') as pbar:
                for symbol in symbols:
                    csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
                    df = fetch_mt5_latest(symbol, interval, last_timestamps.get(symbol))
                    if df is not None:
                        current_timestamp = df['DateTime'].iloc[-1]
                        current_close = df['Close'].iloc[-1]
                        data_buffers[symbol].append(df)
                        logging.info(f'Buffered MT5 data for {symbol}: {current_timestamp}, Close={current_close}, Spread={df["Spread"].iloc[-1]}')
                        print(f'Fetched {symbol} from MT5 at {current_timestamp}: Close={current_close} (new data)')
                        last_timestamps[symbol] = current_timestamp
                        last_prices[symbol] = current_close
                        if len(data_buffers[symbol]) >= flush_interval:
                            df_to_write = pd.concat(data_buffers[symbol], ignore_index=True)
                            with open(csv_path, 'a', newline='') as f:
                                df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=False, sep=';')
                            logging.info(f'Flushed {len(data_buffers[symbol])} rows from MT5 to {csv_path}')
                            data_buffers[symbol] = []
                        # Generate signal and execute (using MT5 price to avoid divergence)
                        signal, _, qty = generate_signal(df)  # Use MT5 df for signal
                        order_params = align_and_validate(symbol, signal, qty, current_close)
                        if order_params:
                            send_mt5_order(order_params)
                    else:
                        print(f'No new data from MT5 for {symbol}.')
                    pbar.update(1)
            sleep_time = align_to_next_interval(interval)
            if sleep_time == 0:
                sleep_time = update_sec
            time.sleep(sleep_time)
        except KeyboardInterrupt:
            print('Live mode stopped.')
            logging.info('Live mode stopped by user')
            for symbol in symbols:
                if data_buffers[symbol]:
                    csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
                    df_to_write = pd.concat(data_buffers[symbol], ignore_index=True)
                    with open(csv_path, 'a', newline='') as f:
                        df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=False, sep=';')
                    logging.info(f'Flushed {len(data_buffers[symbol])} rows to {csv_path} on exit')
            mt5.shutdown()
            break
        except Exception as e:
            logging.error(f'Error in live mode: {e}')
            time.sleep(update_sec)