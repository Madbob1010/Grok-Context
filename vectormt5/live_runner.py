# live_runner.py
import time
import pandas as pd
import MetaTrader5 as mt5
from datetime import datetime
import vectorbt as vbt
import logging
import asyncio
import platform

# Ubuntu check
is_ubuntu = platform.system() == "Linux" and "ubuntu" in platform.release().lower()
if is_ubuntu:
    print("Live trading skipped on Ubuntu.")
    exit()

# Logging setup
logging.basicConfig(
    filename='tradelog.txt',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# MT5 connection
async def connect_mt5(attempt=0, max_retries=3):
    if attempt >= max_retries:
        logging.error("Max reconnections reached; exiting.")
        return False
    mt5.shutdown()
    await asyncio.sleep(2 ** attempt)
    if not mt5.initialize(login="846788", password="Hw7#ApmFfxlJ8P", server="Coinexx-demo"):
        logging.error(f"MT5 initialization failed: {mt5.last_error()}")
        return await connect_mt5(attempt + 1)
    if not mt5.terminal_info().connected:
        logging.error("MT5 terminal not connected")
        mt5.shutdown()
        return False
    logging.info("Connected to MT5")
    return True

# Configuration
SYMBOL = "EURUSD"  # Adjust as needed
TIMEFRAME = mt5.TIMEFRAME_M1  # 1-minute bars
LOT_SIZE = 0.01  # Adjust based on risk
SLEEP_SECONDS = 60  # Polling interval
MAX_BARS = 1000  # Max bars in buffer
MAX_RETRIES = 3

# Data buffer
data = pd.DataFrame(columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])

# Fetch latest bars
def fetch_latest_bars(symbol, timeframe, count=1):
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
    if rates is None or len(rates) == 0:
        logging.error(f"Failed to fetch rates: {mt5.last_error()}")
        return None
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.rename(columns={
        'time': 'Timestamp',
        'open': 'Open',
        'high': 'High',
        'low': 'Low',
        'close': 'Close',
        'tick_volume': 'Volume'
    }, inplace=True)
    df.set_index('Timestamp', inplace=True)
    return df[['Open', 'High', 'Low', 'Close', 'Volume']]

# Send market order
async def send_market_order(symbol, lot, action):
    for attempt in range(MAX_RETRIES):
        try:
            point = mt5.symbol_info(symbol).point
            price = mt5.symbol_info_tick(symbol).ask if action == "buy" else mt5.symbol_info_tick(symbol).bid
            spread = mt5.symbol_info(symbol).spread * point
            if spread > 0.0005:
                logging.warning(f"Spread too high: {spread}")
                return False

            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL,
                "price": price,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC  # Adjust per broker
            }

            result = mt5.order_send(request)
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                logging.error(f"Order failed: {result.comment}, Error: {mt5.last_error()}")
                await asyncio.sleep(2 ** attempt)
                continue
            logging.info(f"Order executed: {action} {lot} lots of {symbol} at {price}, Spread: {spread}")
            return True
        except Exception as e:
            logging.error(f"Order attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(2 ** attempt)
    return False

# Example strategy function
def your_strategy(df):
    # Simple placeholder: buy if last close > last open, sell if last close < last open
    if df.empty:
        return pd.Series([False]), pd.Series([False])
    entries = df['Close'] > df['Open']
    exits = df['Close'] < df['Open']
    return entries, exits

# Main loop
async def main_loop():
    while True:
        positions = mt5.positions_get(symbol=SYMBOL)
        if positions and len(positions) > 0:
            logging.info("Position already open; skipping trade.")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        new_bars = await asyncio.to_thread(fetch_latest_bars, SYMBOL, TIMEFRAME, 1)
        if new_bars is None:
            logging.warning("No new bars; retrying...")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        global data
        data = pd.concat([data, new_bars]).drop_duplicates().iloc[-MAX_BARS:]

        try:
            entries, exits = your_strategy(data)
        except Exception as e:
            logging.error(f"Strategy error: {e}")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        if entries.iloc[-1]:
            logging.info(f"Buy signal detected at {datetime.now()}")
            await send_market_order(SYMBOL, LOT_SIZE, "buy")
        elif exits.iloc[-1]:
            logging.info(f"Sell signal detected at {datetime.now()}")
            await send_market_order(SYMBOL, LOT_SIZE, "sell")

        await asyncio.sleep(SLEEP_SECONDS)

# Run
if __name__ == "__main__":
    if asyncio.run(connect_mt5()):
        try:
            asyncio.run(main_loop())
        except KeyboardInterrupt:
            logging.info("Stopping live trading...")
        finally:
            mt5.shutdown()
    else:
        logging.error("Exiting due to MT5 connection failure.")