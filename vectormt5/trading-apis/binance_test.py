import pandas as pd
import requests
import os
import pytz
from datetime import datetime, timedelta
import time
import logging

# Setup logging
log_dir = 'C:/Users/Jamie/dash/vectormt5/trading-apis/binance-test/log'
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(f'{log_dir}/binance_log.log', mode='a'),
        logging.StreamHandler()
    ]
)

# Define local timezone (AST, UTC-4 for Nova Scotia)
LOCAL_TZ = pytz.timezone('America/Halifax')

# Symbol mapping
SYMBOL_MAP = {'1': 'BTCUSDT', '2': 'ETHUSDT', '3': 'XRPUSDT'}

def fetch_binance_klines(symbol='BTCUSDT', interval='1m', start_time=None, end_time=None, limit=1000):
    """Fetch OHLCV data from Binance API and convert timestamps to AST."""
    try:
        base_url = 'https://api.binance.com/api/v3/klines'
        data = []
        current_start = start_time
        while True:
            params = {'symbol': symbol, 'interval': interval, 'limit': limit}
            if current_start:
                params['startTime'] = int(current_start.timestamp() * 1000)
            if end_time:
                params['endTime'] = int(end_time.timestamp() * 1000)
            response = requests.get(base_url, params=params)
            if response.status_code != 200:
                logging.error(f'API request failed: {response.status_code} {response.text}')
                return None
            klines = response.json()
            if not klines:
                break
            data.extend(klines)
            current_start = datetime.fromtimestamp(klines[-1][0] / 1000, tz=pytz.UTC) + timedelta(minutes=1 if interval.endswith('m') else 60 if interval.endswith('h') else 86400)
            if len(klines) < limit:
                break
            time.sleep(0.1)  # Rate limit
        if not data:
            logging.warning(f'No data fetched for {symbol}.')
            return None
        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_asset_volume', 'number_of_trades', 'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'])
        # Convert UTC timestamp to AST
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms').dt.tz_localize('UTC').dt.tz_convert(LOCAL_TZ)
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].astype({'open': 'float', 'high': 'float', 'low': 'float', 'close': 'float', 'volume': 'float'})
        return df
    except Exception as e:
        logging.error(f'Error fetching data for {symbol}: {e}')
        return None

if __name__ == '__main__':
    print('Configure Binance Live Data Feed Settings:')
    symbol_input = input('Enter symbol(s) (1=BTCUSDT, 2=ETHUSDT, 3=XRPUSDT; comma-separated or single): ')
    symbols = [SYMBOL_MAP.get(s.strip(), None) for s in symbol_input.split(',')]
    symbols = [s for s in symbols if s]  # Filter invalid
    if not symbols:
        print('Invalid symbol selection.')
        logging.error('Invalid symbol selection')
        exit()
    interval = input('Interval (e.g., 1m, 5m, 1h): ')
    preload_days = int(input('Preload days of historical data (0 to skip): '))
    update_sec = int(input('Update interval in seconds (e.g., 60): '))
    output_dir = 'C:/Users/Jamie/dash/vectormt5/trading-apis/binance-test/live_data'
    os.makedirs(output_dir, exist_ok=True)  # Create the live_data directory if it doesn't exist
    last_prices = {}  # Track last close prices per symbol
    for symbol in symbols:
        csv_path = f'{output_dir}/{symbol}_live.csv'
        # Wipe existing CSV
        if os.path.exists(csv_path):
            os.remove(csv_path)
            logging.info(f'Wiped existing {csv_path}')
        # Preload historical data if requested (for initial population)
        if preload_days > 0:
            start_time = datetime.now(pytz.UTC) - timedelta(days=preload_days)
            end_time = datetime.now(pytz.UTC)
            logging.info(f'Preloading {preload_days} days for {symbol}')
            df = fetch_binance_klines(symbol, interval, start_time, end_time)
            if df is not None:
                df.to_csv(csv_path, index=False)
                last_prices[symbol] = df['close'].iloc[-1] if not df.empty else None
                logging.info(f'Preloaded data to {csv_path}')
            else:
                print(f'Failed to preload data for {symbol}.')
        else:
            last_prices[symbol] = None
    logging.info(f'Starting live mode for {", ".join(symbols)} at {interval}, updating every {update_sec}s')
    print(f'Live mode: Fetching latest {interval} data every {update_sec}s. Appending to per-symbol CSVs (AST timestamps) in {output_dir}. Press Ctrl+C to stop.')
    while True:
        try:
            for symbol in symbols:
                csv_path = f'{output_dir}/{symbol}_live.csv'
                df = fetch_binance_klines(symbol, interval, limit=1)
                if df is not None:
                    current_close = df['close'].iloc[-1]
                    if last_prices.get(symbol) is None or current_close != last_prices[symbol]:
                        print(f'Fetched {symbol} at {df["timestamp"].iloc[-1]}: Close={current_close} (change detected)')
                        with open(csv_path, 'a') as f:
                            df.to_csv(f, header=not os.path.exists(csv_path), index=False)
                        logging.info(f'Appended live data to {csv_path} (price change)')
                        last_prices[symbol] = current_close
                    else:
                        print(f'No price change for {symbol}; skipping append.')
                else:
                    print(f'No new data fetched for {symbol}.')
            time.sleep(update_sec)
        except KeyboardInterrupt:
            print('Live mode stopped.')
            logging.info('Live mode stopped by user')
            break