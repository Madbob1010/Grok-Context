import json
import logging
import os

from dash_app.config import settings

def load_config(config_path: str) -> dict:
    """Load and validate JSON configuration file, falling back to settings.py if needed."""
    try:
        if os.path.exists(config_path):
            with open(config_path) as f:
                config = json.load(f)
            required_keys = ['entry_indicators', 'exit_indicators', 'plotting', 'paths']
            for key in required_keys:
                if key not in config:
                    raise ValueError(f"Config missing required key: {key}")
            # Validate MACD parameters
            for ind in config['entry_indicators'] + config['exit_indicators']:
                if ind['name'] == 'MACD':
                    fast_max = max(ind['params']['fastperiod'])
                    slow_min = ind['params']['slowperiod'][0]  # Use start of range as min
                    if fast_max >= slow_min:
                        raise ValueError(f"Invalid MACD params: max fastperiod ({fast_max}) must be less than min slowperiod ({slow_min})")
        else:
            logging.warning(f"Config file {config_path} not found, using settings.py defaults")
            config = {
                'entry_indicators': settings.INDICATORS['entry_indicators'],
                'exit_indicators': settings.INDICATORS['exit_indicators'],
                'rsi_threshold': settings.INDICATORS['rsi_threshold'],
                'lstm': settings.LSTM_PARAMS,
                'plotting': {
                    'template': settings.PLOT_TEMPLATE,
                    'height': settings.PLOT_HEIGHT,
                    'width': settings.PLOT_WIDTH
                },
                'paths': {
                    'data_dir': str(settings.DATA_DIR),
                    'results_dir': str(settings.RESULTS_DIR),
                    'plots_dir': str(settings.PLOTS_DIR)
                },
                'log_level': 'INFO',
                'multiprocessing_timeout': 300
            }
        return config
    except Exception as e:
        logging.error(f"Failed to load config from {config_path}: {e}")
        raise
