from talib import MACD
import pandas as pd
import logging

def generate_signal(df, csv_path, min_periods=35):
    """
    Generate a trading signal using MACD with a sufficient number of closing prices.
    
    Args:
        df (pd.DataFrame): Latest DataFrame from MT5 (single row).
        csv_path (str): Path to the CSV file containing historical data.
        min_periods (int): Minimum number of periods required for MACD (default: 35).
    
    Returns:
        tuple: (signal, close_price, qty) or (None, None, None) if insufficient data.
    """
    # Initialize a list to hold closing prices
    close_prices = []

    # Try to load historical data from CSV
    try:
        if pd.io.common.file_exists(csv_path):
            historical_df = pd.read_csv(csv_path, sep=';')
            if 'Close' in historical_df.columns and len(historical_df) >= min_periods - 1:
                close_prices = historical_df['Close'].tail(min_periods - 1).tolist()
                logging.debug(f"Loaded {len(close_prices)} closing prices from {csv_path}")
    except Exception as e:
        logging.warning(f"Error reading CSV {csv_path}: {e}")

    # Append the latest close price from the input DataFrame
    if not df.empty and 'Close' in df.columns:
        close_prices.append(df['Close'].iloc[-1])
    else:
        logging.error("Input DataFrame is empty or missing 'Close' column")
        return None, None, None

    # Check if we have enough data for MACD
    if len(close_prices) < min_periods:
        logging.warning(f"Insufficient data for MACD: {len(close_prices)}/{min_periods} periods")
        return None, None, None

    # Convert to pandas Series for MACD calculation
    close_series = pd.Series(close_prices)

    # Calculate MACD
    try:
        macd, signal_line, _ = MACD(close_series, fastperiod=12, slowperiod=26, signalperiod=9)
        if pd.isna(macd.iloc[-1]) or pd.isna(signal_line.iloc[-1]):
            logging.warning("MACD calculation returned NaN values")
            return None, None, None

        # Generate signal
        signal = 'buy' if macd.iloc[-1] > signal_line.iloc[-1] else 'sell'
        close_price = close_series.iloc[-1]
        qty = 0.1  # Fixed quantity
        logging.info(f"Generated signal for {signal} at close={close_price}")
        return signal, close_price, qty
    except Exception as e:
        logging.error(f"Error calculating MACD: {e}")
        return None, None, None