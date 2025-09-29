import pandas as pd
import logging

def validate_data(df):
    if df.empty:
        logging.warning("Empty dataframe received.")
        return False
    if df[['Open', 'High', 'Low', 'Close', 'Tick Volume']].isnull().any().any():
        logging.error("Data contains NaN values.")
        return False
    if (df[['Open', 'High', 'Low', 'Close']] <= 0).any().any():
        logging.error("Data contains invalid (negative or zero) prices.")
        return False
    if df['DateTime'].duplicated().any():
        logging.error("Duplicate timestamps detected in data.")
        return False
    if (df['High'] < df['Low']).any() or \
       (df['Close'] > df['High']).any() or \
       (df['Close'] < df['Low']).any():
        logging.error("Invalid OHLC data: High < Low or Close outside High/Low.")
        return False
    return True