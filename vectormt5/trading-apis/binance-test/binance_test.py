import pandas as pd
import requests
import os
import pytz
from datetime import datetime, timedelta
import time
import logging
from pathlib import Path
import json
from tqdm import tqdm
from tenacity import retry, stop_after_attempt, wait_exponential

# Setup logging
def setup_logging(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(f'{log_dir}/binance_log.log', mode='a'),
            logging.StreamHandler()
        ]
    )

def load_config():
    config_path = Path('C:/Users/Jamie/dash/vectormt5/trading-apis/binance-test/config.json')
    default_config = {
        'log_dir': 'C:/Users/Jamie/dash/vectormt5/trading-apis/binance-test/log',
        'output_dir': 'C:/Users/Jamie/dash/vectormt5/trading-apis/binance-test/live_data',
        'symbol_map': {'1': 'BTCUSDT', '2': 'ETHUSDT', '3': 'XRPUSDT'},
        'timezone': 'America/Halifax'
    }
    if not config_path.exists():
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with config_path.open('w') as f:
            json.dump(default_config, f, indent=4)
        logging.info(f'Created default config at {config_path}')
    try:
        with config_path.open('r') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f'Error loading config: {e}')
        exit()

def get_valid_symbols():
    try:
        response = requests.get('https://api.binance.com/api/v3/exchangeInfo', timeout=10)
        if response.status_code != 200:
            logging.error(f'Failed to fetch exchange info: {response.status_code} {response.text}')
            return set()
        data = response.json()
        return {s['symbol'] for s in data['symbols'] if s['status'] == 'TRADING'}
    except Exception as e:
        logging.error(f'Error fetching valid symbols: {e}')
        return set()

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

@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def fetch_binance_klines(symbol='BTCUSDT', interval='1m', start_time=None, end_time=None, limit=1000):
    try:
        base_url = 'https://api.binance.com/api/v3/klines'
        data = []
        current_start = start_time
        while True:
            params = {'symbol': symbol, 'interval': interval, 'limit': limit}
            if current_start:
                params['startTime'] = int(current_start.timestamp() * 1000)
            if end_time:
                params['endTime'] = int(end_time.timestamp() * 1000)
            response = requests.get(base_url, params=params, timeout=10)
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                logging.warning(f'Rate limit exceeded for {symbol}. Waiting {retry_after}s.')
                time.sleep(retry_after)
                continue
            if response.status_code != 200:
                logging.error(f'API request failed for {symbol}: {response.status_code} {response.text}')
                return None
            used_weight = int(response.headers.get('X-MBX-USED-WEIGHT-1M', 0))
            if used_weight > 1000:
                logging.warning(f'High API weight ({used_weight}/1200). Delaying...')
                time.sleep(5)
            klines = response.json()
            if not klines:
                break
            data.extend(klines)
            current_start = datetime.fromtimestamp(klines[-1][0] / 1000, tz=pytz.UTC) + timedelta(seconds=get_interval_seconds(interval))
            if len(klines) < limit or (end_time and current_start >= end_time):
                break
            time.sleep(0.1)
        if not data:
            logging.warning(f'No data fetched for {symbol}.')
            return None
        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_asset_volume', 'number_of_trades', 'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'])
        df['DateTime'] = pd.to_datetime(df['timestamp'], unit='ms').dt.tz_localize('UTC').dt.tz_convert(LOCAL_TZ).dt.strftime('%Y.%m.%d %H:%M:%S')
        df = df[['DateTime', 'open', 'high', 'low', 'close', 'volume']].astype({'open': 'float', 'high': 'float', 'low': 'float', 'close': 'float', 'volume': 'float'})
        df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Tick Volume'})
        df['Real Volume'] = 0
        df['Spread'] = 0
        df = df[['DateTime', 'Open', 'High', 'Low', 'Close', 'Tick Volume', 'Real Volume', 'Spread']]
        if not validate_data(df):
            logging.error(f"Validation failed for {symbol} data.")
            return None
        return df
    except Exception as e:
        logging.error(f'Error fetching data for {symbol}: {e}')
        return None

def save_trading_parameters(symbol, interval, output_dir):
    params_path = Path(output_dir) / f'{symbol}_{interval}_params.json'
    trading_params = {
        'symbol': symbol,
        'best_parameters': {
            'AD': {},
            'WILLR': {'timeperiod': 21}
        },
        'best_return': 0.0,
        'use_lstm': False,
        'plot_filepath': f'data/plots/backtest_{symbol}_{interval}.html'
    }
    try:
        with params_path.open('w') as f:
            json.dump(trading_params, f, indent=4)
        logging.info(f'Saved trading parameters to {params_path}')
    except Exception as e:
        logging.error(f'Error saving trading parameters for {symbol}: {e}')

if __name__ == '__main__':
    config = load_config()
    log_dir = config['log_dir']
    output_dir = config['output_dir']
    SYMBOL_MAP = config['symbol_map']
    LOCAL_TZ = pytz.timezone(config['timezone'])
    setup_logging(log_dir)

    print('Configure Binance Live Data Feed Settings:')
    symbol_input = input('Enter symbol(s) (1=BTCUSDT, 2=ETHUSDT, 3=XRPUSDT; comma-separated or single): ')
    valid_symbols = get_valid_symbols()
    symbols = [SYMBOL_MAP.get(s.strip(), None) for s in symbol_input.split(',')]
    symbols = [s for s in symbols if s and s in valid_symbols]
    if not symbols:
        print('Invalid or non-trading symbol selection.')
        logging.error('Invalid or non-trading symbol selection')
        exit()
    interval = input('Interval (e.g., 1m, 5m, 1h, 1d): ')
    if interval not in VALID_INTERVALS:
        print(f'Error: Unsupported interval: {interval}. Valid intervals: {", ".join(VALID_INTERVALS)}')
        logging.error(f'Invalid interval: {interval}')
        exit()
    try:
        update_sec = get_interval_seconds(interval)
    except ValueError as e:
        print(f'Error: {e}')
        logging.error(f'Invalid interval: {e}')
        exit()
    preload_days = int(input('Preload days of historical data (0 to skip): '))
    os.makedirs(output_dir, exist_ok=True)
    last_timestamps = {}
    last_prices = {}
    data_buffers = {symbol: [] for symbol in symbols}
    flush_interval = 1

    for symbol in tqdm(symbols, desc='Preloading symbols'):
        csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
        if os.path.exists(csv_path):
            os.remove(csv_path)
            logging.info(f'Wiped existing {csv_path}')
        if preload_days > 0:
            end_time = datetime.now(pytz.UTC).replace(second=0, microsecond=0)
            start_time = end_time - timedelta(days=preload_days)
            logging.info(f'Preloading {preload_days} days for {symbol} from {start_time} to {end_time}')
            df = fetch_binance_klines(symbol, interval, start_time, end_time)
            if df is not None:
                df = df[df['DateTime'] < end_time.astimezone(LOCAL_TZ).strftime('%Y.%m.%d %H:%M:%S')]
                if not df.empty:
                    df.to_csv(csv_path, index=False, sep=';')
                    save_trading_parameters(symbol, interval, output_dir)
                    last_timestamps[symbol] = df['DateTime'].iloc[-1]
                    last_prices[symbol] = df['Close'].iloc[-1]
                    logging.info(f'Preloaded {len(df)} rows to {csv_path}')
                else:
                    logging.warning(f'No valid historical data after filtering for {symbol}.')
            else:
                print(f'Failed to preload data for {symbol}.')
                logging.error(f'Failed to preload data for {symbol}')
        else:
            last_timestamps[symbol] = None
            last_prices[symbol] = None

    logging.info(f'Starting live mode for {", ".join(symbols)} at {interval}, updating every {update_sec}s')
    print(f'Live mode: Fetching latest {interval} data every {update_sec}s. Appending to per-symbol CSVs in {output_dir}. Press Ctrl+C to stop.')
    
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
                    df = fetch_binance_klines(symbol, interval, limit=1)
                    if df is not None:
                        current_timestamp = df['DateTime'].iloc[-1]
                        current_close = df['Close'].iloc[-1]
                        if last_timestamps.get(symbol) is None or \
                           (current_timestamp > last_timestamps[symbol] and
                            (last_prices[symbol] is None or current_close != last_prices[symbol])):
                            data_buffers[symbol].append(df)
                            logging.info(f'Buffered data for {symbol}: {current_timestamp}, Close={current_close}')
                            print(f'Fetched {symbol} at {current_timestamp}: Close={current_close} (new data)')
                            last_timestamps[symbol] = current_timestamp
                            last_prices[symbol] = current_close
                            if len(data_buffers[symbol]) >= flush_interval:
                                df_to_write = pd.concat(data_buffers[symbol], ignore_index=True)
                                with open(csv_path, 'a', newline='') as f:
                                    df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=False, sep=';')
                                logging.info(f'Flushed {len(data_buffers[symbol])} rows to {csv_path}')
                                data_buffers[symbol] = []
                        else:
                            print(f'No new data or price change for {symbol} at {current_timestamp}.')
                    else:
                        print(f'No new data fetched for {symbol}.')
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
            break
        except Exception as e:
            logging.error(f'Error in live mode: {e}')
            time.sleep(update_sec)