import pandas as pd

from typing import Dict, Optional, Tuple, Set
from trading_bot.backtest.backtester.compute_indicator import compute_indicator
from trading_bot.backtest.backtester.apply_condition import apply_condition
from trading_bot.backtest.backtester.combine_signals import combine_signals

def run_backtest_helper(args: Tuple[Tuple, pd.DataFrame, Optional[pd.Series], Optional[float], Dict, set]) -> Tuple[Tuple, pd.Series, pd.Series, Dict, Optional[float], set]:
    """Helper function for backtesting a single parameter combination with local cache."""
    param_combo, df, lstm_signals, rsi_threshold, indicators_dict, smoothing_log_buffer = args
    indicator_series = {}
    local_cache = {}  # Local cache for this process

    for name, params_tuple in param_combo:
        indicator = indicators_dict.get(name)
        if not indicator:
            continue
        params = dict(params_tuple)
        series_dict = compute_indicator(df, indicator, params, cache=local_cache, smoothed_indicators=smoothing_log_buffer)
        if not series_dict:
            continue
        indicator_series.update(series_dict)

    if not indicator_series:
        return param_combo, pd.Series(False, index=df.index), pd.Series(False, index=df.index), {}, rsi_threshold, set()

    indicator_df = pd.DataFrame(indicator_series)
    indicator_df['close'] = df['close']

    entry_signals = []
    exit_signals = []
    for name, params_tuple in param_combo:
        indicator = indicators_dict.get(name)
        if not indicator:
            continue
        params = dict(params_tuple)
        condition_template = indicator['condition_template']
        signal = apply_condition(indicator_df, condition_template, indicator, params, rsi_threshold)
        if indicator['type'] in ['entry', 'both']:
            entry_signals.append(signal)
        if indicator['type'] in ['exit', 'both']:
            exit_signals.append(signal)

    entry_logic = next((indicators_dict[name].get('entry_logic', 'AND') for name, _ in param_combo), 'AND')
    exit_logic = next((indicators_dict[name].get('exit_logic', 'AND') for name, _ in param_combo), 'AND')
    entries = combine_signals(entry_signals, entry_logic)
    exits = combine_signals(exit_signals, exit_logic)

    if lstm_signals is not None:
        entries = entries & lstm_signals
        exits = exits & ~lstm_signals

    if entries.isnull().any() or exits.isnull().any():
        return param_combo, pd.Series(False, index=df.index), pd.Series(False, index=df.index), {}, rsi_threshold, set()

    return param_combo, entries, exits, indicator_series, rsi_threshold, smoothing_log_buffer
