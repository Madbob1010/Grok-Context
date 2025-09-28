import pandas as pd
import requests
import os
from datetime import datetime, timedelta
import time
import logging

# Setup logging
log_dir = 'C:/Users/Jamie/dash/vectormt5/trading-apis'
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(f'{log_dir}/binance_log.log', mode='a'),
        logging.StreamHandler()
    ]
)

def fetch_binance_klines(symbol='BTCUSDT', interval='1m', start_time=None, end_time=None, limit=1000):
    """Fetch OHLCV data from Binance API."""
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
            current_start = datetime.fromtimestamp(klines[-1][0] / 1000) + timedelta(minutes=1 if interval.endswith('m') else 60 if interval.endswith('h') else 86400)
            if len(klines) < limit:
                break
            time.sleep(0.1)  # Rate limit
        if not data:
            logging.warning(f'No data fetched for {symbol}.')
            return None
        df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_asset_volume', 'number_of_trades', 'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']].astype({'open': 'float', 'high': 'float', 'low': 'float', 'close': 'float', 'volume': 'float'})
        return df
    except Exception as e:
        logging.error(f'Error fetching data for {symbol}: {e}')
        return None

if __name__ == '__main__':
    print('Configure Binance Data Feed Settings:')
    symbol = input('Enter symbol (BTCUSDT, ETHUSDT, XRPUSDT): ').upper()
    mode = input('Mode (historical/live): ').lower()
    interval = input('Interval (e.g., 1m, 5m, 1h): ')
    mt5_symbol = symbol.replace('USDT', 'USD')
    output_dir = 'C:/Users/Jamie/dash/vectormt5/trading-apis'
    
    if mode == 'historical':
        days = int(input('Number of days back (e.g., 7): '))
        start_time = datetime.now() - timedelta(days=days)
        end_time = datetime.now()
        logging.info(f'Fetching historical {symbol} {interval} data for {days} days')
        df = fetch_binance_klines(symbol, interval, start_time, end_time)
        if df is not None:
            raw_csv = f'{output_dir}/{symbol}_{interval}_historical.csv'
            mt5_csv = f'{output_dir}/{mt5_symbol}_{interval}.csv'
            df.to_csv(raw_csv, index=False)
            # Format for MT5 import
            df['DateTime'] = df['timestamp'].dt.strftime('%Y.%m.%d %H:%M')
            df = df[['DateTime', 'open', 'high', 'low', 'close', 'volume']].rename(columns={'open':'Open', 'high':'High', 'low':'Low', 'close':'Close', 'volume':'Volume'})
            df.to_csv(mt5_csv, index=False, sep=',', header=False)
            print(f'Formatted CSV saved to {mt5_csv}. Import to MT5 History Center for {mt5_symbol} {interval.upper()}.')
            logging.info(f'Historical data saved to {raw_csv} and {mt5_csv}')
        else:
            print('Failed to fetch historical data.')
    elif mode == 'live':
        update_sec = int(input('Update interval in seconds (e.g., 60): '))
        csv_path = f'{output_dir}/{symbol}_live.csv'
        logging.info(f'Starting live mode for {symbol} at {interval}, updating every {update_sec}s')
        print(f'Live mode: Fetching latest {interval} data every {update_sec}s. Appending to {csv_path}. Press Ctrl+C to stop.')
        while True:
            try:
                df = fetch_binance_klines(symbol, interval, limit=1)
                if df is not None:
                    print(f'Fetched {symbol} at {df["timestamp"].iloc[-1]}: Close={df["close"].iloc[-1]}')
                    with open(csv_path, 'a') as f:
                        df.to_csv(f, header=not os.path.exists(csv_path), index=False)
                    logging.info(f'Appended live data to {csv_path}')
                else:
                    print('No new data fetched.')
                time.sleep(update_sec)
            except KeyboardInterrupt:
                print('Live mode stopped.')
                logging.info('Live mode stopped by user')
                break
    else:
        print('Invalid mode. Choose "historical" or "live".')
        logging.error('Invalid mode selected')