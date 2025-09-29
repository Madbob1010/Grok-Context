from pathlib import Path
import json
import logging

def load_config(results_file=None):
    config_path = Path(r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\config.json')
    default_config = {
        'log_dir': r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\log',
        'output_dir': r'C:\Users\Jamie\dash\vectormt5\trading-apis\mt5-bridge-crypto\live_data',
        'timezone': 'America/Halifax',
        'trading_parameters': {
            'symbol': 'BTCUSD',
            'best_parameters': {
                'WILLR': {'timeperiod': 21}
            }
        }
    }
    # Load config.json if it exists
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
    
    # Override trading parameters with results file if provided
    if results_file and Path(results_file).exists():
        try:
            with Path(results_file).open('r') as f:
                results = json.load(f)
                default_config['trading_parameters'] = {
                    'symbol': results.get('symbol', 'BTCUSD'),
                    'best_parameters': results.get('best_parameters', default_config['trading_parameters']['best_parameters'])
                }
                logging.info(f'Loaded trading parameters from {results_file}')
        except Exception as e:
            logging.warning(f'Error loading results file {results_file}: {e}. Using default trading parameters.')
    
    return default_config