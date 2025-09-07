import pandas as pd
import logging
from trading_bot.utils.helpers import apply_condition, combine_signals

def generate_signals(config, indicator_series, df, best_params_dict, rsi_threshold):
    if not indicator_series or df.empty:
        logging.warning("Empty indicators or DataFrame")
        return False, False
    
    indicator_df = pd.DataFrame(indicator_series)
    indicator_df['close'] = df['close']
    
    entry_signals = []
    exit_signals = []
    for indicator in config['entry_indicators']:
        params = best_params_dict.get(indicator['name'], {})
        signal = apply_condition(indicator_df, indicator['condition_template'], indicator, params, rsi_threshold)
        entry_signals.append(signal)
    for indicator in config['exit_indicators']:
        params = best_params_dict.get(indicator['name'], {})
        signal = apply_condition(indicator_df, indicator['condition_template'], indicator, params, rsi_threshold)
        exit_signals.append(signal)
    
    entry_logic = config.get('entry_logic', 'AND')
    exit_logic = config.get('exit_logic', 'AND')
    entries = combine_signals(entry_signals, entry_logic)
    exits = combine_signals(exit_signals, exit_logic)
    
    return entries.iloc[-1], exits.iloc[-1]