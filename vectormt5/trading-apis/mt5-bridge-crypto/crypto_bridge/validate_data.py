import pandas as pd
import logging

def validate_data(df):
    if df.empty:
        logging.warning("Empty dataframe received.")
        return False
    if df[['Open', 'High', 'Low', 'close', 'Tick Volume']].isnull().any().any():
        logging.error("Data contains NaN values.")
        return False
    if (df[['Open', 'High', 'Low', 'close']] <= 0).any().any():
        logging.error("Data contains invalid (negative or zero) prices.")
        return False
    if df.index.duplicated().any():
        logging.error("Duplicate timestamps detected in data.")
        return False
    if (df['High'] < df['Low']).any() or (df['close'] > df['High']).any() or (df['close'] < df['Low']).any():
        logging.error("Invalid OHLC data: High < Low or Close outside High/Low.")
        return False
    return True