import pandas as pd
import MetaTrader5 as mt5
import logging
from validate_data import validate_data
logging.getLogger('numba').setLevel(logging.WARNING)

def fetch_mt5_historical(broker_symbol, interval, start_time, end_time, local_tz):
    logging.info("Fetching historical data for %s, interval: %s, from %s to %s", broker_symbol, interval, start_time, end_time)
    
    timeframe_map = {
        '1m': mt5.TIMEFRAME_M1, '3m': mt5.TIMEFRAME_M3, '5m': mt5.TIMEFRAME_M5,
        '15m': mt5.TIMEFRAME_M15, '30m': mt5.TIMEFRAME_M30, '1h': mt5.TIMEFRAME_H1,
        '2h': mt5.TIMEFRAME_H2, '4h': mt5.TIMEFRAME_H4, '6h': mt5.TIMEFRAME_H6,
        '8h': mt5.TIMEFRAME_H8, '12h': mt5.TIMEFRAME_H12, '1d': mt5.TIMEFRAME_D1,
        '3d': mt5.TIMEFRAME_D1, '1w': mt5.TIMEFRAME_W1, '1M': mt5.TIMEFRAME_MN1
    }
    timeframe = timeframe_map.get(interval, mt5.TIMEFRAME_M1)
    
    if not mt5.symbol_select(broker_symbol, True):
        logging.error("Failed to select symbol %s in Market Watch: %s", broker_symbol, mt5.last_error())
        return None
    logging.debug("Selected symbol %s in Market Watch", broker_symbol)
    
    rates = mt5.copy_rates_range(broker_symbol, timeframe, start_time, end_time)
    if rates is None or len(rates) == 0:
        logging.error("Failed to fetch historical rates for %s: %s", broker_symbol, mt5.last_error())
        return None
    logging.debug("Fetched %d historical rates for %s", len(rates), broker_symbol)
    
    tick = mt5.symbol_info_tick(broker_symbol)
    if tick is None:
        logging.error("Failed to fetch tick for %s: %s", broker_symbol, mt5.last_error())
        return None
    
    df = pd.DataFrame(rates)
    df['DateTime'] = pd.to_datetime(df['time'], unit='s').dt.tz_localize('UTC').dt.tz_convert(local_tz).dt.strftime('%Y.%m.%d %H:%M:%S')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'close', 'tick_volume': 'Tick Volume'})  # 'close' lowercase for backtester compat
    df['Real Volume'] = 0
    df['Spread'] = tick.ask - tick.bid
    df = df[['DateTime', 'Open', 'High', 'Low', 'close', 'Tick Volume', 'Real Volume', 'Spread']]
    df.set_index(pd.to_datetime(df['DateTime'], format='%Y.%m.%d %H:%M:%S'), inplace=True)  # Index as timestamp for backtester compat
    df.drop(columns=['DateTime'], inplace=True)
    
    if not validate_data(df):
        logging.error("Validation failed for %s MT5 historical data", broker_symbol)
        return None
    
    logging.info("Successfully fetched and validated %d historical rows for %s", len(df), broker_symbol)
    return df