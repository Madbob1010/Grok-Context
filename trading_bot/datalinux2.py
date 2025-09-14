#!/usr/bin/env python3
from dash_app.config.paths import BASE_DIR, DATA_DIR, RESULTS_DIR, PLOTS_DIR

import requests
import pandas as pd
import datetime
import time
import os
import logging
from tqdm import tqdm
from colorama import init, Fore, Style
from typing import Optional
from multiprocessing import Pool, cpu_count
from functools import partial

# Initialize colorama for colored terminal output
init(autoreset=True)

def fetch_binance_1m_data(symbol: str, start_date: datetime.datetime, end_date: datetime.datetime, limit: int = 1000) -> pd.DataFrame:
    """
    Fetch 1-minute historical kline data from Binance API for a given symbol and time range.
    """
    endpoint = "https://api.binance.com/api/v3/klines"
    data = []
    params = {
        "symbol": symbol,
        "interval": "1m",
        "limit": limit,
        "startTime": int(start_date.timestamp() * 1000),
        "endTime": int(end_date.timestamp() * 1000)
    }
    total_minutes = (end_date - start_date).total_seconds() / 60
    total_requests = total_minutes / limit
    print(f"{Fore.MAGENTA}Estimating ~{total_requests:.1f} API calls for {symbol} (~{total_requests * 0.5:.1f}s){Style.RESET_ALL}")
    
    with tqdm(total=total_minutes, desc=f"Fetching {symbol}", unit="min") as pbar:
        while params["startTime"] < params["endTime"]:
            try:
                response = requests.get(endpoint, params=params, timeout=10)
                response.raise_for_status()
                klines = response.json()
                if not klines:
                    break
                data.extend(klines)
                params["startTime"] = klines[-1][0] + 60000
                pbar.update(len(klines))
                time.sleep(0.2)
            except requests.exceptions.RequestException as e:
                logging.error(f"Failed to fetch {symbol}: {e}")
                print(f"{Fore.RED}Error fetching {symbol}, retrying...{Style.RESET_ALL}")
                time.sleep(5)
                continue
    if not data:
        logging.warning(f"No data fetched for {symbol}")
        print(f"{Fore.RED}No data for {symbol}{Style.RESET_ALL}")
        return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume", "num_trades"])
    
    df = pd.DataFrame(data, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "num_trades", "taker_buy_base",
        "taker_buy_quote", "ignore"
    ])
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    df[["open", "high", "low", "close", "volume", "num_trades"]] = df[
        ["open", "high", "low", "close", "volume", "num_trades"]
    ].astype(float)
    return df[["open_time", "open", "high", "low", "close", "volume", "num_trades"]]

def validate_1m_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate 1-minute kline data to ensure accurate candles.
    """
    df = df.rename(columns={"open_time": "timestamp"})
    time_diffs = df["timestamp"].diff().dt.total_seconds().dropna()
    if not (time_diffs == 60).all():
        logging.warning("Timestamp gaps detected, forward-filling...")
        print(f"{Fore.YELLOW}Fixing timestamp gaps...{Style.RESET_ALL}")
        full_index = pd.date_range(start=df["timestamp"].min(), end=df["timestamp"].max(), freq="1min")
        df = df.set_index("timestamp").reindex(full_index).ffill().reset_index()
        df = df.rename(columns={"index": "timestamp"})

    duplicates = df["timestamp"].duplicated().sum()
    if duplicates > 0:
        logging.warning(f"Removing {duplicates} duplicate timestamps...")
        print(f"{Fore.YELLOW}Removing {duplicates} duplicates...{Style.RESET_ALL}")
        df = df.drop_duplicates(subset="timestamp", keep="first")

    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        logging.error("Negative or zero prices detected!")
        raise ValueError("Negative or zero prices detected!")
    if (df["volume"] < 0).any():
        logging.error("Negative volumes detected!")
        raise ValueError("Negative volumes detected!")
    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        logging.error("High price is less than max of open/close/low!")
        raise ValueError("High price is less than max of open/close/low!")
    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        logging.error("Low price is greater than min of open/close/high!")
        raise ValueError("Low price is greater than min of open/close/high!")

    zero_trades = df[df["num_trades"] == 0]
    if not zero_trades.empty:
        logging.info(f"Found {len(zero_trades)} candles with zero trades")
        print(f"{Fore.CYAN}{len(zero_trades)} zero-trade candles found{Style.RESET_ALL}")
    return df

def update_crypto_csv(symbol: str, start_date: datetime.datetime, end_date: datetime.datetime, data_dir: str) -> str:
    """
    Update CSV file for a cryptocurrency with new 1-minute data, using date range in filename.
    Returns the path to the saved CSV.
    """
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")
    filename = f"{symbol}_1m_{start_str}:{end_str}.csv"
    csv_path = os.path.join(os.path.expanduser(data_dir), filename)

    if os.path.exists(csv_path):
        df_existing = pd.read_csv(csv_path)
        df_existing["timestamp"] = pd.to_datetime(df_existing["timestamp"])
        logging.info(f"Existing {symbol} data: {df_existing['timestamp'].min()} to {df_existing['timestamp'].max()}")
        last_timestamp = df_existing["timestamp"].max()
        if last_timestamp >= end_date:
            logging.info(f"No new data to fetch for {symbol}")
            print(f"{Fore.GREEN}No new data for {symbol}{Style.RESET_ALL}")
            return csv_path
        start_date = last_timestamp + datetime.timedelta(minutes=1)
    else:
        df_existing = pd.DataFrame()

    logging.info(f"Fetching {symbol} from {start_date} to {end_date}")
    df_new = fetch_binance_1m_data(symbol, start_date, end_date)
    if df_new.empty:
        logging.warning(f"No new data fetched for {symbol}")
        print(f"{Fore.RED}No new data for {symbol}{Style.RESET_ALL}")
        return csv_path if os.path.exists(csv_path) else ""

    df_new = validate_1m_data(df_new)
    df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    df_combined = validate_1m_data(df_combined)

    df_combined.to_csv(csv_path, index=False)
    logging.info(f"Updated {symbol} CSV saved to {csv_path}")
    print(f"{Fore.GREEN}✔ Saved {symbol} to {csv_path}{Style.RESET_ALL}")
    return csv_path

def reprocess_csv(csv_path: str, start_date: Optional[datetime.datetime], end_date: Optional[datetime.datetime], timeframe: str, data_dir: str) -> str:
    """
    Reprocess a CSV file to filter by time range and resample to a specified timeframe.
    """
    try:
        df = pd.read_csv(csv_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.set_index('timestamp')
        
        # Filter by time range if specified
        if start_date:
            df = df[df.index >= start_date]
        if end_date:
            df = df[df.index <= end_date]
        
        if df.empty:
            logging.warning(f"No data after filtering for {csv_path}")
            print(f"{Fore.RED}No data after filtering for {csv_path}{Style.RESET_ALL}")
            return ""
        
        # Resample to target timeframe
        if timeframe != '1min':
            df = df.resample(timeframe).agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'volume': 'sum',
                'num_trades': 'sum'
            }).dropna()
        
        # Reset index and prepare for saving
        df = df.reset_index()
        
        # Generate new filename
        symbol = os.path.basename(csv_path).split('_')[0]
        start_str = df['timestamp'].min().strftime("%Y-%m-%d")
        end_str = df['timestamp'].max().strftime("%Y-%m-%d")
        new_filename = f"{symbol}_{timeframe}_{start_str}:{end_str}.csv"
        new_csv_path = os.path.join(data_dir, new_filename)
        
        # Save reprocessed CSV
        df.to_csv(new_csv_path, index=False)
        logging.info(f"Reprocessed CSV saved to {new_csv_path}")
        print(f"{Fore.GREEN}✔ Reprocessed CSV saved to {new_csv_path}{Style.RESET_ALL}")
        return new_csv_path
    except Exception as e:
        logging.error(f"Error reprocessing {csv_path}: {e}")
        print(f"{Fore.RED}Error reprocessing {csv_path}: {e}{Style.RESET_ALL}")
        return ""

def process_symbol(symbol: str, start_date: datetime.datetime, end_date: datetime.datetime, data_dir: str) -> str:
    """
    Helper function to process a single symbol for multiprocessing.
    """
    print(f"\n{Fore.MAGENTA}🚀 Processing {symbol} 🚀{Style.RESET_ALL}")
    try:
        csv_path = update_crypto_csv(symbol, start_date, end_date, data_dir)
        print(f"{Fore.GREEN}🎉 {symbol} completed!{Style.RESET_ALL}")
        return csv_path if csv_path else ""
    except Exception as e:
        logging.error(f"Error processing {symbol}: {e}")
        print(f"{Fore.RED}❌ Error with {symbol}: {e}{Style.RESET_ALL}")
        return ""

def fetch_multiple_cryptos(symbols: list, start_date: datetime.datetime, end_date: datetime.datetime, data_dir: str = "/home/madbob10/Dash/data/") -> list:
    """
    Fetch and update 1-minute data for multiple cryptocurrencies using multiprocessing.
    Returns a list of saved CSV paths.
    """
    os.makedirs(os.path.expanduser(data_dir), exist_ok=True)
    total_symbols = len(symbols)
    saved_paths = []
    
    # Use multiprocessing if multiple symbols, otherwise process sequentially
    if len(symbols) > 1:
        # Determine number of processes (use up to cpu_count, but cap at number of symbols)
        num_processes = min(cpu_count(), len(symbols))
        print(f"{Fore.CYAN}Starting multiprocessing with {num_processes} processes for {total_symbols} symbols...{Style.RESET_ALL}")
        
        # Create a partial function with fixed arguments
        process_func = partial(process_symbol, start_date=start_date, end_date=end_date, data_dir=data_dir)
        
        # Use Pool to process symbols in parallel
        with Pool(processes=num_processes) as pool:
            results = pool.map(process_func, symbols)
        
        # Collect valid paths
        saved_paths = [path for path in results if path]
    else:
        # Process single symbol sequentially
        print(f"{Fore.CYAN}Processing single symbol: {symbols[0]}{Style.RESET_ALL}")
        csv_path = process_symbol(symbols[0], start_date, end_date, data_dir)
        if csv_path:
            saved_paths.append(csv_path)
    
    print(f"{Fore.GREEN}🎉 Processed {len(saved_paths)}/{total_symbols} symbols successfully!{Style.RESET_ALL}")
    return saved_paths

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    
    symbols = ["BTCUSDT", "XRPUSDT", "ETHUSDT", "XLMUSDT"]  # Example: ["BTCUSDT"] for single symbol
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=7)
    data_dir = DATA_DIR
    
    print(f"{Fore.CYAN}Starting crypto data fetch for {len(symbols)} symbols...{Style.RESET_ALL}")
    saved_paths = fetch_multiple_cryptos(symbols, start_date, end_date, data_dir=data_dir)
    print(f"{Fore.GREEN}🎉 All done! Check CSVs in {data_dir}{Style.RESET_ALL}")
    print(f"Saved files: {saved_paths}")