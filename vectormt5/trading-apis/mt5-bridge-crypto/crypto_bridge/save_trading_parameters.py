from pathlib import Path
import json
import logging
logging.getLogger('numba').setLevel(logging.WARNING)
def save_trading_parameters(symbol, interval, output_dir):
    params_path = Path(output_dir) / f'{symbol}{interval}params.json'
    trading_params = {
        'symbol': symbol,
        'best_combo': [{'name': 'RSI', 'params': {'timeperiod': 14}}, {'name': 'EMA', 'params': {'timeperiod': 50}}],  # Basic strat
        'rsi_threshold': 50,
        'entry_logic': 'AND',
        'exit_logic': 'AND',
        'use_lstm': False,
        'best_return': 0.0,
        'plot_filepath': f'data/plots/backtest{symbol}{interval}.html'
    }
    try:
        with params_path.open('w') as f:
            json.dump(trading_params, f, indent=4)
        logging.info(f'Saved trading parameters to {params_path}')
    except Exception as e:
        logging.error(f'Error saving trading parameters for {symbol}: {e}')