import pandas as pd

def combine_signals(signals: list, logic: str) -> pd.Series:
    """Combine multiple boolean signals using the specified logic."""
    if not signals or not signals[0].index.size:
        return pd.Series(False, index=signals[0].index if signals else None)
    if logic.upper() == "AND":
        return pd.concat(signals, axis=1).all(axis=1)
    elif logic.upper() == "OR":
        return pd.concat(signals, axis=1).any(axis=1)
    else:
        raise ValueError(f"Invalid logic: {logic}")
