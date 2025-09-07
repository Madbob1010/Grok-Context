import pandas as pd
import logging
import threading
from .config import SIGNALS_DIR, pip_value

file_lock = threading.Lock()

def log_signal(signal, df):
    if signal not in ['buy', 'sell']:
        logging.error(f"Invalid signal: {signal}")
        return
    if df.empty or 'close' not in df.columns:
        logging.error("Invalid DataFrame")
        return
    
    args = {
        'timestamp': df.index[-1],
        'buy': signal == 'buy',
        'sell': signal == 'sell',
        'stop_loss': True,
        'buy_price': df['close'].iloc[-1] if signal == 'buy' else False,
        'sell_price': df['close'].iloc[-1] if signal == 'sell' else False,
        'stop_loss_style': 'static',
        'stop_loss_price': (df['close'].iloc[-1] - 100 * pip_value) if signal == 'buy' else (df['close'].iloc[-1] + 100 * pip_value),
        'take_profit': False,
        'take_profit_price': False,
        'Momentum': False,
        'HMM_Follow': False
    }
    
    try:
        with file_lock:
            signal_file = SIGNALS_DIR / f"trade_signals_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
            with open(signal_file, 'a') as f:
                pd.DataFrame([args]).to_csv(f, header=not signal_file.exists(), index=False, line_terminator='\n')
        logging.info(f"Logged {signal} signal at {args['timestamp']} to {signal_file}")
    except Exception as e:
        logging.error(f"Error logging signal: {e}")