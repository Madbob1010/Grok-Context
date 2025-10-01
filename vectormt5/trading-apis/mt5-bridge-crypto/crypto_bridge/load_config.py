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
            'best_combo': [
                {'name': 'RSI', 'params': {'timeperiod': 14}},
                {'name': 'EMA', 'params': {'timeperiod': 50}}
            ],  # Basic RSI + EMA strat
            'rsi_threshold': 50,
            'entry_logic': 'AND',
            'exit_logic': 'AND',
            'use_lstm': False,
            'lstm_params': {'lookback': 60, 'epochs': 10, 'batch_size': 32},  # Added for LSTM
            'entry_indicators': [
                {'name': 'RSI', 'type': 'entry', 'function': 'RSI', 'params': {'timeperiod': 14}, 'condition_template': 'RSI < 30', 'plot': True},
                {'name': 'EMA', 'type': 'entry', 'function': 'EMA', 'params': {'timeperiod': 50}, 'condition_template': 'close > EMA', 'plot': True}
            ],
            'exit_indicators': [
                {'name': 'RSI', 'type': 'exit', 'function': 'RSI', 'params': {'timeperiod': 14}, 'condition_template': 'RSI > 70', 'plot': True},
                {'name': 'EMA', 'type': 'exit', 'function': 'EMA', 'params': {'timeperiod': 50}, 'condition_template': 'close < EMA', 'plot': True}
            ]
        }
    }
    
    # Load config.json if it exists
    if config_path.exists():
        try:
            with config_path.open('r') as f:
                config = json.load(f)
            default_config.update(config)
            logging.info("Loaded configuration: log_dir=%s, output_dir=%s, timezone=%s", default_config['log_dir'], default_config['output_dir'], default_config['timezone'])
            logging.debug("Full config.json content: %s", config)
        except Exception as e:
            logging.warning("Error loading config: %s. Using default config.", e)
    else:
        logging.info("No config file found at %s. Using default config: log_dir=%s, output_dir=%s, timezone=%s", config_path, default_config['log_dir'], default_config['output_dir'], default_config['timezone'])
    
    # Override trading parameters with backtest results file if provided
    if results_file and Path(results_file).exists():
        try:
            with Path(results_file).open('r') as f:
                results = json.load(f)
            # Map backtester results to trading_parameters
            default_config['trading_parameters'] = {
                'symbol': results.get('symbol', 'BTCUSD'),
                'best_combo': results.get('best_combo', default_config['trading_parameters']['best_combo']),
                'rsi_threshold': results.get('rsi_threshold'),
                'entry_logic': results.get('entry_logic', 'AND'),
                'exit_logic': results.get('exit_logic', 'AND'),
                'use_lstm': results.get('use_lstm', False),
                'lstm_params': results.get('lstm_params', default_config['trading_parameters']['lstm_params']),  # Added for LSTM
                'entry_indicators': [ind for ind in results.get('entry_indicators', [])],
                'exit_indicators': [ind for ind in results.get('exit_indicators', [])]
            }
            logging.info("Loaded trading parameters from backtest: symbol=%s, best_combo=%s", default_config['trading_parameters']['symbol'], default_config['trading_parameters']['best_combo'])
            logging.debug("Full results file content: %s", results)
        except Exception as e:
            logging.warning("Error loading results file %s: %s. Using default trading parameters.", results_file, e)
    else:
        logging.info("No results file found at %s. Using default trading parameters: symbol=%s, best_combo=%s", results_file, default_config['trading_parameters']['symbol'], default_config['trading_parameters']['best_combo'])
    
    return default_config