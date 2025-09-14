import pandas as pd
import numpy as np

from trading_bot.utils.helpers import INDICATOR_FUNCTIONS, INDICATOR_COLUMNS
from sklearn.preprocessing import MinMaxScaler

def build_feature_tensor_from_config(config: dict, df: pd.DataFrame) -> np.ndarray:
    from trading_bot.utils.helpers import INDICATOR_FUNCTIONS, INDICATOR_COLUMNS
    from sklearn.preprocessing import MinMaxScaler

    feature_series_list = []

    # Core engineered features 💥
    if 'close' in df.columns:
        feature_series_list.append(df['close'].ffill().bfill())
    if 'volume' in df.columns:
        feature_series_list.append(df['volume'].ffill().bfill())
    df['volatility'] = df['close'].rolling(window=14).std().ffill().bfill()
    feature_series_list.append(df['volatility'])

    df['hour_norm'] = df.index.to_series().dt.hour / 23.0
    feature_series_list.append(df['hour_norm'].ffill().bfill())

    df['RSI_14'] = df['close'].rolling(window=14).apply(lambda x: (x.diff().gt(0).sum() / len(x)) * 100).ffill().bfill()
    df['MACD_diff_12_26_9'] = df['close'].ewm(span=12).mean() - df['close'].ewm(span=26).mean()
    df['MACD_diff_12_26_9'] = df['MACD_diff_12_26_9'].ffill().bfill()

    feature_series_list.append(df['RSI_14'])
    feature_series_list.append(df['MACD_diff_12_26_9'])

    # Strategy indicators from config 🎯
    all_indicators = config['entry_indicators'] + [
        ind for ind in config['exit_indicators'] if ind not in config['entry_indicators']
    ]

    for indicator in all_indicators:
        try:
            func = INDICATOR_FUNCTIONS[indicator['function']]
            required_cols = INDICATOR_COLUMNS[indicator['function']]
            if not all(col in df.columns for col in required_cols):
                continue

            args = [df[col].values for col in required_cols] + list(indicator['params'].values())
            result = func(*args)
            if not result or len(result) == 0:
                continue

            if isinstance(result, tuple):
                for arr in result:
                    s = pd.Series(arr, index=df.index).ffill().bfill()
                    feature_series_list.append(s)
            else:
                s = pd.Series(result, index=df.index).ffill().bfill()
                feature_series_list.append(s)

        except Exception:
            continue

    if len(feature_series_list) == 0:
        raise ValueError("❌ No valid features found to build LSTM tensor")

    feature_matrix = pd.concat(feature_series_list, axis=1)
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(feature_matrix.values)

    return scaled
