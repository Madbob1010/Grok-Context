import pandas as pd
import os
import logging
from datetime import datetime, timedelta
import time
import pytz
from tqdm import tqdm
import MetaTrader5 as mt5
import sys
import os

# Resolve the full path to the "~\dash" directory
dash_path = os.path.join(os.path.expanduser("~"), "dash")

# Add the path to sys.path
if dash_path not in sys.path:
    sys.path.append(dash_path)

print(f"Added {dash_path} to sys.path")


# Imports from backtester for unified trading logic
from trading_bot.backtest.backtester.compute_indicator import compute_indicator
from trading_bot.backtest.backtester.apply_condition import apply_condition
from trading_bot.backtest.backtester.combine_signals import combine_signals
from trading_bot.backtest.backtester.rewrite_condition import rewrite_condition
from trading_bot.backtest.backtester.build_feature_tensor_from_config import build_feature_tensor_from_config
from trading_bot.models.lstm import train_lstm_model
from trading_bot.utils.helpers import setup_pytorch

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

if __name__ == "__main__":
    # Load config and trading parameters
    logging.info("Starting trading system initialization")
    results_file = r'C:\Users\Jamie\dash\data\results\backtest_results_BTCUSDT_config.json'  # Updated path
    config = load_config(results_file=results_file)
    log_dir = config['log_dir']
    output_dir = config['output_dir']
    LOCAL_TZ = pytz.timezone(config['timezone'])
    trading_parameters = config['trading_parameters']
    
    # Log trading logic (now from backtester config)
    logging.info("Trading logic imported from backtester: Indicators=%s, Entry Logic=%s, Exit Logic=%s, Use LSTM=%s",
                 [ind['name'] for ind in trading_parameters['best_combo']],
                 trading_parameters['entry_logic'],
                 trading_parameters['exit_logic'],
                 trading_parameters['use_lstm'])
    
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
        logging.error("Invalid or non-trading symbol selection. Input: %s, Valid symbols: %s..., All symbols: %s...", symbol_input, ", ".join(sorted(list(valid_symbols))[:5]), ", ".join(sorted(list(all_symbols))[:5]))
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
    
    # Preload historical data if requested
    if preload_days > 0:
        end_time = datetime.now(pytz.UTC)
        start_time = end_time - timedelta(days=preload_days)
        for symbol in symbols:
            df_historical = fetch_mt5_historical(symbol, interval, start_time.timestamp(), end_time.timestamp(), LOCAL_TZ)
            if df_historical is not None:
                csv_path = f'{output_dir}/{symbol}_{interval}_live.csv'
                df_historical.to_csv(csv_path, index=True, sep=';')  # Save with index
                logging.info("Preloaded %d days of historical data for %s to %s", preload_days, symbol, csv_path)
    
    # Align to next interval boundary
    initial_sleep = align_to_next_interval(interval)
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
                        current_timestamp = df.index[-1]
                        current_close = df['close'].iloc[-1]
                        data_buffers[symbol].append(df)
                        print(f'Fetched {symbol} from MT5 at {current_timestamp}: Close={current_close} (new data)')
                        last_timestamps[symbol] = current_timestamp.strftime('%Y.%m.%d %H:%M:%S')
                        last_prices[symbol] = current_close
                        if len(data_buffers[symbol]) >= flush_interval:
                            df_to_write = pd.concat(data_buffers[symbol], ignore_index=False)
                            with open(csv_path, 'a', newline='') as f:
                                df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=True, sep=';')
                            logging.info("Flushed %d rows to %s", len(data_buffers[symbol]), csv_path)
                            data_buffers[symbol] = []
                        
                        # Generate signal using imported backtester logic
                        logging.debug("Generating signal for %s using backtester logic", symbol)
                        signal, close_price, qty = generate_signal(df, csv_path, config)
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
                    df_to_write = pd.concat(data_buffers[symbol], ignore_index=False)
                    with open(csv_path, 'a', newline='') as f:
                        df_to_write.to_csv(f, header=not os.path.exists(csv_path), index=True, sep=';')
                    logging.info("Flushed %d rows to %s on exit", len(data_buffers[symbol]), csv_path)
            mt5.shutdown()
            logging.info("MT5 connection closed")
            break
        except Exception as e:
            logging.error("Error in live mode: %s", e)
            time.sleep(update_sec)