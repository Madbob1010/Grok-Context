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
                logging.debug(f"Loaded {len(close_prices)} prices from {csv_path}")
    except Exception as e:
        logging.warning(f"Error reading CSV {csv_path}: {e}")

    # Append latest prices from input DataFrame
    if not df.empty and all(col in df.columns for col in ['High', 'Low', 'Close']):
        high_prices.append(df['High'].iloc[-1])
        low_prices.append(df['Low'].iloc[-1])
        close_prices.append(df['Close'].iloc[-1])
    else:
        logging.error("Input DataFrame is empty or missing required columns")
        return None, None, None

    # Check if enough data for WILLR
    min_periods = timeperiod
    if len(close_prices) < min_periods:
        logging.warning(f"Insufficient data for WILLR: {len(close_prices)}/{min_periods} periods")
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

        # Generate signal
        signal = 'buy' if willr.iloc[-1] > -20 else 'sell' if willr.iloc[-1] < -80 else None
        if signal is None:
            logging.info(f"No signal generated: WILLR={willr.iloc[-1]:.2f}")
            return None, None, None

        close_price = close_series.iloc[-1]
        qty = 0.1  # Fixed quantity
        logging.info(f"Generated {signal} signal: WILLR={willr.iloc[-1]:.2f}, Close={close_price}")
        return signal, close_price, qty
    except Exception as e:
        logging.error(f"Error calculating WILLR: {e}")
        return None, None, None