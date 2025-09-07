import pandas as pd
from .config import SIGNALS_DIR
from .components.backtest import moving_average_crossover

def generate_signals(config, indicator_series, data, best_params_dict, rsi_threshold):
    """Generate trading signals using VectorBT."""
    if data.empty:
        return False, False
    entries, exits = moving_average_crossover(data)
    signals = pd.DataFrame(index=data.index)
    signals['buy'] = entries
    signals['sell'] = exits
    signals['price'] = data['close']
    signals = signals[signals['buy'] | signals['sell']].dropna()
    signals['timestamp'] = signals.index
    signals['signal'] = signals.apply(lambda x: 'buy' if x['buy'] else 'sell', axis=1)
    if not signals.empty:
        signal_file = SIGNALS_DIR / f"trade_signals_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
        signals[['timestamp', 'signal', 'price']].to_csv(signal_file, mode='a', header=not signal_file.exists(), index=False)
    return signals['buy'].any(), signals['sell'].any()