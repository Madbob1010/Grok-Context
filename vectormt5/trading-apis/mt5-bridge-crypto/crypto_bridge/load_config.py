from pathlib import Path
import json
import logging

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