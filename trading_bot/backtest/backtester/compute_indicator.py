import pandas as pd
import logging

from typing import Dict, Optional
from trading_bot.utils.helpers import INDICATOR_FUNCTIONS, INDICATOR_COLUMNS

def compute_indicator(df: pd.DataFrame, indicator: Dict, params: Dict, cache: Optional[Dict] = None, smoothed_indicators: Optional[set] = None) -> Dict[str, pd.Series]:
    # === Optimization #7: Define noisy indicators to smooth ===
    NOISY_INDICATORS = {
        'RSI', 'RSID', 'RSIK', 'CCI', 'WILLR', 'STOCH', 'STOCHRSI',
        'MOM', 'ROC', 'ROCP', 'ROCR', 'TRIX', 'ULTOSC', 'CMO',
        'ADOSC', 'PPO', 'MomentumSlope'
    }

    """Compute indicator series with caching."""
    cache_key = (indicator['name'], frozenset(params.items()))
    if cache and cache_key in cache:
        return cache[cache_key]

    func = INDICATOR_FUNCTIONS[indicator['function']]
    required_cols = INDICATOR_COLUMNS[indicator['function']]

    if not all(col in df.columns for col in required_cols):
        return {}

    args = [df[col].values for col in required_cols] + list(params.values())

    try:
        result = func(*args)
        if len(result) == 0:  # Handle empty result from calculate_macd_talib
            return {}
    except Exception as e:
        return {}

    param_str = '_'.join(f"{k}_{str(v).replace('.', '_')}" for k, v in params.items())
    if 'output_names' in indicator:
        output_names = indicator['output_names']
        if not isinstance(result, tuple) or len(result) != len(output_names):
            return {}
        series_dict = {}
        for name, arr in zip(output_names, result):
            if arr.size > 0:
                raw_series = pd.Series(arr, index=df.index).ffill()
                if indicator['name'].upper() in NOISY_INDICATORS:
                    raw_series = raw_series.rolling(window=5).mean().ffill()
                    if smoothed_indicators is not None:
                        smoothed_indicators.add(indicator['name'].upper())
                        logging.info(f"Smoothing applied to {indicator['name'].upper()} → {name} with params {params}")
                series_dict[f"{indicator['name']}_{name}_{param_str}"] = raw_series
    else:
        raw_series = pd.Series(result, index=df.index).ffill()

        # === Optimization #7: Auto-smooth noisy indicators ===
        if indicator['name'].upper() in NOISY_INDICATORS:
            raw_series = raw_series.rolling(window=5).mean().ffill()
            if smoothed_indicators is not None:
                smoothed_indicators.add(indicator['name'].upper())

        series_dict = {f"{indicator['name']}_{param_str}": raw_series}

    if cache is not None:
        cache[cache_key] = series_dict
    return series_dict
