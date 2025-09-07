import time
import threading
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from .data_handler import read_new_data, df
from .signal_generation import generate_signals
from .strategy import load_strategy_config, compute_indicators
from .config import INPUT_SHARED_DIR, CONFIG_DIR, RESULTS_DIR

class CSVHandler(FileSystemEventHandler):
    def __init__(self, csv_path, callback):
        self.csv_path = csv_path
        self.callback = callback

    def on_modified(self, event):
        if event.src_path == str(self.csv_path):
            self.callback()

def start_monitoring(csv_path, symbol='BTCUSDT'):
    """Start monitoring the selected CSV file for updates."""
    config_path = CONFIG_DIR / 'config.json'
    best_params_path = RESULTS_DIR / f'results_{symbol}.pkl'
    config, best_params_dict, rsi_threshold, use_lstm, indicators_dict = load_strategy_config(config_path, best_params_path, symbol)

    def on_csv_modified():
        new_rows = read_new_data(csv_path)
        if not new_rows.empty:
            indicator_series = compute_indicators(df, indicators_dict, best_params_dict)
            generate_signals(config, indicator_series, df, best_params_dict, rsi_threshold)

    observer = Observer()
    handler = CSVHandler(Path(csv_path), on_csv_modified)
    observer.schedule(handler, path=str(Path(csv_path).parent), recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()