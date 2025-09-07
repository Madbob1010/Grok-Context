import pandas as pd
from pathlib import Path

df = pd.DataFrame()

def update_file(file_path, initial_candles=1000):
    global df
    try:
        if Path(file_path).suffix.lower() != '.csv':
            print(f"Skipping non-CSV file: {file_path}")
            return pd.DataFrame()
        new_data = pd.read_csv(file_path)
        print(f"Columns in {file_path}: {new_data.columns.tolist()}")  # Debug
        # Check for common timestamp column names
        timestamp_col = next((col for col in ['timestamp', 'time', 'date', 'Date', 'Time', 'Timestamp'] if col in new_data.columns), None)
        if not timestamp_col:
            print(f"No timestamp column in {file_path}")
            return pd.DataFrame()
        # Normalize OHLC column names
        col_map = {col.lower(): col for col in new_data.columns}
        required_cols = ['open', 'high', 'low', 'close']
        if not all(col in col_map for col in required_cols):
            print(f"Missing OHLC columns in {file_path}: {required_cols}")
            return pd.DataFrame()
        # Rename columns to lowercase
        new_data.columns = [col.lower() for col in new_data.columns]
        new_data[timestamp_col.lower()] = pd.to_datetime(new_data[timestamp_col.lower()], errors='coerce')
        if new_data[timestamp_col.lower()].isna().all():
            print(f"Invalid timestamps in {file_path}")
            return pd.DataFrame()
        new_data.set_index(timestamp_col.lower(), inplace=True)
        if new_data.empty:
            print(f"Empty data in {file_path}")
            return pd.DataFrame()
        df = new_data.tail(initial_candles)
        print(f"Data loaded: {len(df)} rows")  # Debug
        return df
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return pd.DataFrame()