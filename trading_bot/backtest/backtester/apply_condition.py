import pandas as pd

from typing import Dict, Optional
from trading_bot.backtest.backtester.rewrite_condition import rewrite_condition

def apply_condition(indicator_df: pd.DataFrame, condition_template: str, indicator: Dict, params: Dict, rsi_threshold: Optional[float] = None) -> pd.Series:
    """Apply the condition to generate a boolean series using a template."""
    param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())

    try:
        # Build sanitized parameter string
        param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())

        # Initialize dictionary for template substitution
        series_names = {}

        # Add output series mappings
        if 'output_names' in indicator:
            for name in indicator['output_names']:
                series_names[name] = f"{indicator['name']}_{name}_{param_str}"
        else:
            series_names[indicator['name']] = f"{indicator['name']}_{param_str}"

        # Add static references like 'close'
        series_names['close'] = 'close'  # this matches indicator_df['close']

        # Format the condition string
        try:
            condition = condition_template.format(**series_names)
        except KeyError as e:
            return pd.Series(False, index=indicator_df.index)

    except KeyError as e:
        return pd.Series(False, index=indicator_df.index)

    if rsi_threshold is not None and 'rsi_threshold' in condition:
        condition = condition.replace('rsi_threshold', str(float(rsi_threshold)))  # Ensure numeric conversion

    for name in series_names.values():
        if name not in indicator_df.columns:
            return pd.Series(False, index=indicator_df.index)

    try:
        # Rewrite natural language condition if needed
        condition = rewrite_condition(condition)

        # Evaluate final condition
        local_vars = {str(k): v for k, v in indicator_df.to_dict('series').items()}
        result = eval(condition, {}, local_vars)

        return pd.Series(result).astype(bool).fillna(False)
    except Exception as e:
        return pd.Series(False, index=indicator_df.index)
