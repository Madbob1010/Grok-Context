import pandas as pd
import MetaTrader5 as mt5
import logging
from validate_data import validate_data

def fetch_mt5_latest(broker_symbol, interval, last_timestamp, local_tz):
    timeframe_map = {
        '1m': mt5.TIMEFRAME_M1, '3m': mt5.TIMEFRAME_M3, '5m': mt5.TIMEFRAME_M5,
        '15m': mt5.TIMEFRAME_M15, '30m': mt5.TIMEFRAME_M30, '1h': mt5.TIMEFRAME_H1,
        '2h': mt5.TIMEFRAME_H2, '4h': mt5.TIMEFRAME_H4, '6h': mt5.TIMEFRAME_H6,
        '8h': mt5.TIMEFRAME_H8, '12h': mt5.TIMEFRAME_H12, '1d': mt5.TIMEFRAME_D1,
        '3d': mt5.TIMEFRAME_D1, '1w': mt5.TIMEFRAME_W1, '1M': mt5.TIMEFRAME_MN1
    }
    timeframe = timeframe_map.get(interval, mt5.TIMEFRAME_M1)
    if not mt5.symbol_select(broker_symbol, True):
        logging.error(f"Failed to select symbol {broker_symbol} in Market Watch: {mt5.last_error()}")
        return None
    rates = mt5.copy_rates_from_pos(broker_symbol, timeframe, 0, 1)
    if rates is None or len(rates) == 0:
        logging.error(f"Failed to fetch latest rates for {broker_symbol}: {mt5.last_error()}")
        return None
    tick = mt5.symbol_info_tick(broker_symbol)
    if tick is None:
        logging.error(f"Failed to fetch tick for {broker_symbol}: {mt5.last_error()}")
        return None
    df = pd.DataFrame(rates)
    df['DateTime'] = pd.to_datetime(df['time'], unit='s').dt.tz_localize('UTC').dt.tz_convert(local_tz).dt.strftime('%Y.%m.%d %H:%M:%S')
    df = df.rename(columns={'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'tick_volume': 'Tick Volume'})
    df['Real Volume'] = 0
    df['Spread'] = tick.ask - tick.bid
    df = df[['DateTime', 'Open', 'High', 'Low', 'Close', 'Tick Volume', 'Real Volume', 'Spread']]
    if last_timestamp and df['DateTime'].iloc[-1] <= last_timestamp:
        return None
    if not validate_data(df):
        logging.error(f"Validation failed for {broker_symbol} MT5 data.")
        return None
    logging.info(f"Fetched latest MT5 data for {broker_symbol}: {df['DateTime'].iloc[-1]}, Close={df['Close'].iloc[-1]}, Spread={df['Spread'].iloc[-1]}")
    return df