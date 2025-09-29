
import pandas as pd
import os
import logging
from datetime import datetime, timedelta
import time
import pytz
from tqdm import tqdm
import MetaTrader5 as mt5
from setup_logging import setup_logging
from load_config import load_config
from get_valid_symbols import get_valid_symbols
from get_interval_seconds import get_interval_seconds, VALID_INTERVALS
from align_to_next_interval import align_to_next_interval
from fetch_mt5_historical import fetch_mt5_historical
from fetch_mt5_latest import fetch_mt5_latest
from generate_signal import generate_signal
from align_and_validate import align_and_validate
from send_mt5_order import send_mt5_order
from save_trading_parameters import save_trading_parameters

if __name__ == '__main__':
    # Load config and trading parameters
    logging.info("Starting trading system initialization")
    results_file = r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\results_BTCUSDT.json'
    config = load_config(results_file=results_file)
    log_dir = config['log_dir']
    output_dir = config['output_dir']
    LOCAL_TZ = pytz.timezone(config['timezone'])
    trading_parameters = config['trading_parameters']
    
    # Log trading logic
    timeperiod = trading_parameters['best_parameters'].get('WILLR', {}).get('timeperiod', 21)
    logging.info("Trading logic: Williams %%R (timeperiod=%d), Buy: WILLR > -20, Sell: WILLR < -80", timeperiod)
    
    setup_logging(log_dir)

    # Initialize MT5
    logging.info("Initializing MT5 connection")
    if not mt5.initialize():
        logging.error("MT5 initialization failed")
        exit()
    logging.info("MT5 connected successfully")

    # Get user input
    print('Configure Cross-Provider Trading Settings:')
    logging.info("Prompting for user input")
    symbol_input = input('Enter MT5 symbol(s) (e.g., BTCUSD, ETHUSD, XRPUSD; comma-separated or single): ')
    valid_symbols = get_valid_symbols()
    symbols = [s.strip() for s in symbol_input.split(',')]
    symbols = [s for s in symbols if s in valid_symbols]
    if not symbols:
        all_symbols = valid_symbols
        print(f'Invalid or non-trading symbol selection. Valid MT5 symbols include: {", ".join(sorted(list(valid_symbols))[:5])}...')
        print(f'All available symbols include: {", ".join(sorted(list(all_symbols))[:5])}...')
        print('Ensure the symbol is in MT5 Market Watch (right-click Market Watch > Show All).')
        logging.error("Invalid or non-trading symbol selection. Input: %s, Valid symbols: %s..., All symbols: %s...", 
                      symbol_input, ", ".join(sorted(list(valid_symbols))[:5]), ", ".join(sorted(list(all_symbols))[:5]))
        mt5.shutdown()
        exit()
    logging.info("Validated symbols: %s", ", ".join(symbols))
    
    interval = input('Interval (e.g., 1m, 5m, 1h, 1d): ')
    if interval not in VALID_INTERVALS:
        print(f'Error: Unsupported interval: {interval}. Valid intervals: {", ".join(VALID_INTERVALS)}')
        logging.error("Invalid interval: %s", interval)
        mt5.shutdown()
        exit()
    logging.info("Selected interval: %s", interval)
    
    try:
        update_sec = get_interval_seconds(interval)
        logging.debug("Interval converted to %d seconds", update_sec)
    except ValueError as e:
        print(f'Error: {e}')
        logging.error("Invalid interval: %s", e)
        mt5.shutdown()
        exit()
    
    preload_days = int(input('Preload days of historical data (0 to skip): '))
    logging.info("Preload days set to: %d", preload_days)
    
    os.makedirs(output_dir, exist_ok=True)
    logging.debug("Output directory ensured: %s", output_dir)
    
    last_timestamps = {}
    last_prices = {}
    data_buffers = {symbol: [] for symbol in symbols}
    flush_interval = 1
    logging.debug("Initialized buffers for symbols: %s", ", ".join(symbols))

    # Preload historical data from MT5
    for symbol in tqdm(symbols, desc='Preloading symbols'):
        csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
        if os.path.exists(csv_path):
            os.remove(csv_path)
            logging.info("Wiped existing CSV: %s", csv_path)
        if preload_days > 0:
            end_time = datetime.now(pytz.UTC).replace(second=0, microsecond=0)
            start_time = end_time - timedelta(days=preload_days)
            df = fetch_mt5_historical(symbol, interval, start_time, end_time, LOCAL_TZ)
            if df is not None:
                df = df[df['DateTime'] < end_time.astimezone(LOCAL_TZ).strftime('%Y.%m.%d %H:%M:%S')]
                if not df.empty:
                    df.to_csv(csv_path, index=False, sep=';')
                    save_trading_parameters(symbol, interval, output_dir)
                    last_timestamps[symbol] = df['DateTime'].iloc[-1]
                    last_prices[symbol] = df['Close'].iloc[-1]
                    logging.info("Preloaded %d rows to %s, last timestamp: %s, last close: %.2f", 
                                 len(df), csv_path, last_timestamps[symbol], last_prices[symbol])
                else:
                    logging.warning("No valid historical data after filtering for %s", symbol)
            else:
                print(f'Failed to preload data for {symbol} from MT5.')
                logging.error("Failed to preload data for %s from MT5", symbol)
        else:
            last_timestamps[symbol] = None
            last_prices[symbol] = None
            logging.debug("Skipped preloading for %s (preload_days=0)", symbol)

    # Live trading loop
    logging.info("Starting live mode for symbols: %s, interval: %s, update every %ds", 
                 ", ".join(symbols), interval, update_sec)
    print(f'Live mode: Fetching {interval} data from MT5 every {update_sec}s, executing on MT5. CSVs in {output_dir}. Press Ctrl+C to stop.')
    
    initial_sleep = align_to_next_interval(interval)
    if initial_sleep > 0:
        print(f'Aligning to next {interval} boundary, waiting {initial_sleep:.2f} seconds...')
        logging.info("Aligning to next %s boundary, waiting %.2f seconds", interval, initial_sleep)
        time.sleep(initial_sleep)
    
    iteration = 0
    while True:
        try:
            iteration += 1
            logging.info("Starting live mode iteration %d", iteration)
            with tqdm(total=len(symbols), desc=f'Live mode iteration {iteration}') as pbar:
                for symbol in symbols:
                    csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
                    logging.debug("Processing symbol %s, CSV: %s", symbol, csv_path)
                    df = fetch_mt5_latest(symbol, interval, last_timestamps.get(symbol), LOCAL_TZ)
                    if df is not None:
                        current_timestamp = df['DateTime'].iloc[-1]
                        current_close = df['Close'].iloc[-1]
                        data_buffers[symbol].append(df)
                        print(f'Fetched {symbol} from MT5 at {current_timestamp}: Close={current_close} (new data)')
                        last_timestamps[symbol] = current_timestamp
                        last_prices[symbol] = current_close
                        if len(data_buffers[symbol]) >= flush_interval:
                            df_to_write = pd.concat(data_buffers[symbol], ignore_index=True)
                            with open(csv_path, 'a', newline='') as f:
                                df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=False, sep=';')
                            logging.info("Flushed %d rows to %s", len(data_buffers[symbol]), csv_path)
                            data_buffers[symbol] = []
                        # Generate signal using WILLR
                        timeperiod = trading_parameters['best_parameters'].get('WILLR', {}).get('timeperiod', 21)
                        logging.debug("Generating signal for %s with WILLR timeperiod=%d", symbol, timeperiod)
                        signal, close_price, qty = generate_signal(df, csv_path, timeperiod)
                        if signal is not None:
                            logging.debug("Signal generated: %s, Close=%.2f, Qty=%.2f", signal, close_price, qty)
                            order_params = align_and_validate(symbol, signal, qty, close_price)
                            if order_params:
                                logging.debug("Order parameters validated: %s", order_params)
                                send_mt5_order(order_params)
                        else:
                            logging.debug("No valid signal for %s at %s", symbol, current_timestamp)
                    else:
                        print(f'No new data from MT5 for {symbol}.')
                        logging.debug("No new data for %s", symbol)
                    pbar.update(1)
            sleep_time = align_to_next_interval(interval)
            if sleep_time == 0:
                sleep_time = update_sec
            logging.debug("Sleeping for %.2f seconds until next iteration", sleep_time)
            time.sleep(sleep_time)
        except KeyboardInterrupt:
            print('Live mode stopped.')
            logging.info("Live mode stopped by user")
            for symbol in symbols:
                if data_buffers[symbol]:
                    csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
                    df_to_write = pd.concat(data_buffers[symbol], ignore_index=True)
                    with open(csv_path, 'a', newline='') as f:
                        df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=False, sep=';')
                    logging.info("Flushed %d rows to %s on exit", len(data_buffers[symbol]), csv_path)
            mt5.shutdown()
            logging.info("MT5 connection closed")
            break
        except Exception as e:
            logging.error("Error in live mode: %s", e)
            time.sleep(update_sec)