import os
from pathlib import Path

# Define base directory relative to settings.py (Dash/dash_app/config -> Dash)
BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_DIR = BASE_DIR / "data/csv_files"
RESULTS_DIR = BASE_DIR / "data/results"
PLOTS_DIR = BASE_DIR / "data/plots"
CONFIG_DIR = BASE_DIR / "settings"

# Create directories if they don't exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# Plotting settings
PLOT_TEMPLATE = "plotly_dark"
PLOT_HEIGHT = 800
PLOT_WIDTH = 1200

# Example indicator configurations (used as fallback if config.json is missing)
INDICATORS = {
    "entry_indicators": [
        {
            "name": "RSI",
            "function": "calculate_rsi_talib",
            "params": {"length": [5, 20, 1]},
            "condition_template": "{RSI} < rsi_threshold",
            "type": "entry",
            "plot": True
        },
        {
            "name": "MACD",
            "function": "calculate_macd_talib",
            "params": {"fastperiod": [10, 16, 2], "slowperiod": [26, 46, 2], "signalperiod": [9, 9, 1]},
            "output_names": ["macd", "signal", "hist"],
            "condition_template": "{macd} > {signal}",
            "type": "entry",
            "plot": ["macd", "signal"]
        }
    ],
    "exit_indicators": [
        {
            "name": "RSI",
            "function": "calculate_rsi_talib",
            "params": {"length": [5, 20, 1]},
            "condition_template": "{RSI} > rsi_threshold",
            "type": "exit",
            "plot": True
        }
    ],
    "entry_logic": "AND",
    "exit_logic": "AND",
    "rsi_threshold": [30, 70, 5]
}

# LSTM parameters
LSTM_PARAMS = {
    "lookback": [10, 20, 5],
    "epochs": [50, 100, 50],
    "batch_size": [32, 64, 32]
}