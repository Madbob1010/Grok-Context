from talib import WILLR
import pandas as pd
import logging

def generate_signal(df, csv_path, timeperiod=21):
    """
    Generate a trading signal using Williams %R with a specified timeperiod.
    
    Args:
        df (pd.DataFrame): Latest DataFrame from MT5 (single row).
        csv_path (str): Path to the CSV file containing historical data.
        timeperiod (int): Periods for WILLR calculation (default: 21).
    
    Returns:
        tuple: (signal, close_price, qty) or (None, None, None) if insufficient data.
    """
    logging.debug("Starting signal generation for CSV: %s, timeperiod: %d", csv_path, timeperiod)
    logging.info("Trading logic: Williams %%R (timeperiod=%d), Buy: WILLR > -20, Sell: WILLR < -80", timeperiod)
    
    # Initialize lists for high, low, close prices
    high_prices = []
    low_prices = []
    close_prices = []

    # Load historical data from CSV
    try:
        if pd.io.common.file_exists(csv_path):
            historical_df = pd.read_csv(csv_path, sep=';')
            if all(col in historical_df.columns for col in ['High', 'Low', 'Close']):
                high_prices = historical_df['High'].tail(timeperiod - 1).tolist()
                low_prices = historical_df['Low'].tail(timeperiod - 1).tolist()
                close_prices = historical_df['Close'].tail(timeperiod - 1).tolist()
                logging.debug("Loaded %d historical prices from %s", len(close_prices), csv_path)
            else:
                logging.warning("CSV %s missing required columns: High, Low, Close", csv_path)
        else:
            logging.debug("No CSV found at %s", csv_path)
    except Exception as e:
        logging.warning("Error reading CSV %s: %s", csv_path, e)

    # Append latest prices from input DataFrame
    if not df.empty and all(col in df.columns for col in ['High', 'Low', 'Close']):
        high_prices.append(df['High'].iloc[-1])
        low_prices.append(df['Low'].iloc[-1])
        close_prices.append(df['Close'].iloc[-1])
        logging.debug("Appended latest prices: High=%.2f, Low=%.2f, Close=%.2f", 
                     df['High'].iloc[-1], df['Low'].iloc[-1], df['Close'].iloc[-1])
    else:
        logging.error("Input DataFrame is empty or missing required columns")
        return None, None, None

    # Check if enough data for WILLR
    min_periods = timeperiod
    if len(close_prices) < min_periods:
        logging.warning("Insufficient data for WILLR: %d/%d periods", len(close_prices), min_periods)
        return None, None, None

    # Convert to pandas Series
    high_series = pd.Series(high_prices)
    low_series = pd.Series(low_prices)
    close_series = pd.Series(close_prices)

    # Calculate WILLR
    try:
        willr = WILLR(high_series, low_series, close_series, timeperiod=timeperiod)
        if pd.isna(willr.iloc[-1]):
            logging.warning("WILLR calculation returned NaN")
            return None, None, None

        logging.debug("Calculated WILLR: %.2f", willr.iloc[-1])

        # Generate signal
        signal = 'buy' if willr.iloc[-1] > -20 else 'sell' if willr.iloc[-1] < -80 else None
        if signal is None:
            logging.info("No signal generated: WILLR=%.2f", willr.iloc[-1])
            return None, None, None

        close_price = close_series.iloc[-1]
        qty = 0.1  # Fixed quantity
        logging.info("Generated %s signal: WILLR=%.2f, Close=%.2f, Qty=%.2f", 
                     signal, willr.iloc[-1], close_price, qty)
        return signal, close_price, qty
    except Exception as e:
        logging.error("Error calculating WILLR: %s", e)
        return None, None, None