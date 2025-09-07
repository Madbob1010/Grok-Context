#!/usr/bin/env python3
import time
import argparse
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
import pandas as pd
import logging
from .config import INPUT_SHARED_DIR, CONFIG_DIR, RESULTS_DIR, SIGNALS_DIR
from .data_handler import df, update_file
from .strategy import load_strategy_config, compute_indicators
from .signal_generation import generate_signals
from .logger import log_signal

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('live_trading_strategy.log'),
        logging.StreamHandler()
    ]
)

class CSVHandler(FileSystemEventHandler):
    def __init__(self, callback):
        self.callback = callback

    def on_modified(self, event):
        if event.src_path.endswith('.csv'):
            self.callback(Path(event.src_path))

def monitor_directory(symbol, config_path, initial_candles):
    best_params_path = RESULTS_DIR / f"results_{symbol}.pkl"
    config, best_params_dict, rsi_threshold, use_lstm, indicators_dict = load_strategy_config(config_path, best_params_path, symbol)

    def on_csv_modified(csv_path):
        global df
        df = update_file(csv_path)
        if not df.empty:
            indicator_series = compute_indicators(df, indicators_dict, best_params_dict)
            entry_signal, exit_signal = generate_signals(config, indicator_series, df, best_params_dict, rsi_threshold)
            if entry_signal:
                log_signal('buy', df)
            if exit_signal:
                log_signal('sell', df)

    observer = Observer()
    handler = CSVHandler(on_csv_modified)
    observer.schedule(handler, path=str(INPUT_SHARED_DIR), recursive=False)
    observer.start()
    return observer

def main():
    parser = argparse.ArgumentParser(description="Live trading script with JSON strategy.")
    parser.add_argument('--symbol', type=str, default='BTCUSDT', help='Trading symbol')
    parser.add_argument('--config', type=str, default=str(CONFIG_DIR / 'config.json'), help='Path to JSON strategy config')
    parser.add_argument('--initial_candles', type=int, default=1000, help='Number of initial candles to load')
    args = parser.parse_args()

    INPUT_SHARED_DIR.mkdir(parents=True, exist_ok=True)
    SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
    logging.info(f"Monitoring directory: {INPUT_SHARED_DIR}")

    observer = monitor_directory(args.symbol, args.config, args.initial_candles)
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
        logging.info("Stopped monitoring")
    observer.join()

if __name__ == "__main__":
    main()