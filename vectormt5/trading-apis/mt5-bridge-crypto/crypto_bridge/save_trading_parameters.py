from pathlib import Path
import json
import logging

def save_trading_parameters(symbol, interval, output_dir):
    params_path = Path(output_dir) / f'{symbol}_{interval}_params.json'
    trading_params = {
        'symbol': symbol,
        'best_parameters': {
            'MACD': {'fast': 12, 'slow': 26, 'signal': 9}
        },
        'best_return': 0.0,
        'plot_filepath': f'data/plots/backtest_{symbol}_{interval}.html'
    }
    try:
        with params_path.open('w') as f:
            json.dump(trading_params, f, indent=4)
        logging.info(f'Saved trading parameters to {params_path}')
    except Exception as e:
        logging.error(f'Error saving trading parameters for {symbol}: {e}')