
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
                logging.info("Loaded configuration: log_dir=%s, output_dir=%s, timezone=%s", 
                             default_config['log_dir'], default_config['output_dir'], default_config['timezone'])
                logging.debug("Full config.json content: %s", config)
        except Exception as e:
            logging.warning("Error loading config: %s. Using default config.", e)
    else:
        logging.info("No config file found at %s. Using default config: log_dir=%s, output_dir=%s, timezone=%s", 
                     config_path, default_config['log_dir'], default_config['output_dir'], default_config['timezone'])
    
    # Override trading parameters with results file if provided
    if results_file and Path(results_file).exists():
        try:
            with Path(results_file).open('r') as f:
                results = json.load(f)
                default_config['trading_parameters'] = {
                    'symbol': results.get('symbol', 'BTCUSD'),
                    'best_parameters': results.get('best_parameters', default_config['trading_parameters']['best_parameters'])
                }
                logging.info("Loaded trading parameters: symbol=%s, best_parameters=%s", 
                             default_config['trading_parameters']['symbol'], 
                             default_config['trading_parameters']['best_parameters'])
                logging.debug("Full results file content: %s", results)
        except Exception as e:
            logging.warning("Error loading results file %s: %s. Using default trading parameters.", results_file, e)
    else:
        logging.info("No results file found at %s. Using default trading parameters: symbol=%s, best_parameters=%s", 
                     results_file, default_config['trading_parameters']['symbol'], 
                     default_config['trading_parameters']['best_parameters'])
    
    return default_config
