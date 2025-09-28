# dash_app/callbacks/live_trading.py
from dash import callback, Output, Input, Dash
import MetaTrader5 as mt5
import pandas as pd
import logging
import asyncio
import platform
import threading
import time
from datetime import datetime

# Logging setup
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mt5_trading.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
SYMBOL = "EURUSD"
TIMEFRAME = mt5.TIMEFRAME_M1
LOT_SIZE = 0.01
SLEEP_SECONDS = 60
MAX_BARS = 1000
MAX_RETRIES = 3

# Global state
LIVE_TRADING_ACTIVE = False
data = pd.DataFrame(columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])

# MT5 connection
async def connect_mt5(attempt=0, max_retries=MAX_RETRIES):
    if attempt >= max_retries:
        logger.error("Max reconnections reached")
        return False
    mt5.shutdown()
    await asyncio.sleep(2 ** attempt)
    if not mt5.initialize(login=846788, password="Hw7#ApmFfxlJ8P", server="Coinexx-demo", timeout=10000):
        logger.error(f"MT5 initialization failed: {mt5.last_error()}")
        return await connect_mt5(attempt + 1)
    if not mt5.terminal_info().connected:
        logger.error("MT5 terminal not connected")
        mt5.shutdown()
        return False
    logger.info("Connected to MT5")
    return True

# Fetch latest bars
def fetch_latest_bars(symbol, timeframe, count=1):
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
    if rates is None or len(rates) == 0:
        logger.error(f"Failed to fetch rates: {mt5.last_error()}")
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
                logger.warning(f"Spread too high: {spread}")
                return False

            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": mt5.ORDER_TYPE_BUY if action == "buy" else mt5.ORDER_TYPE_SELL,
                "price": price,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC
            }

            logger.debug(f"Sending trade request: {request}")
            result = mt5.order_send(request)
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                logger.error(f"Order failed: {result.comment}, Error: {mt5.last_error()}")
                await asyncio.sleep(2 ** attempt)
                continue
            logger.info(f"Order executed: {action} {lot} lots of {symbol} at {price}, Spread: {spread}")
            return True
        except Exception as e:
            logger.error(f"Order attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(2 ** attempt)
    return False

# Strategy function
def your_strategy(df):
    if df.empty:
        logger.debug("DataFrame empty; no signals generated")
        return pd.Series([False]), pd.Series([False])
    entries = df['Close'] > df['Open']
    exits = df['Close'] < df['Open']
    logger.debug(f"Strategy signals: Entries={entries.iloc[-1]}, Exits={exits.iloc[-1]}")
    return entries, exits

# Live trading loop
async def live_trading_loop():
    global data
    while LIVE_TRADING_ACTIVE:
        positions = mt5.positions_get(symbol=SYMBOL)
        if positions and len(positions) > 0:
            logger.info("Position already open; skipping trade")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        new_bars = await asyncio.to_thread(fetch_latest_bars, SYMBOL, TIMEFRAME, 1)
        if new_bars is None:
            logger.warning("No new bars; retrying")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        data = pd.concat([data, new_bars]).drop_duplicates().iloc[-MAX_BARS:]

        try:
            entries, exits = your_strategy(data)
        except Exception as e:
            logger.error(f"Strategy error: {e}")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        if entries.iloc[-1]:
            logger.info(f"Buy signal detected at {datetime.now()}")
            await send_market_order(SYMBOL, LOT_SIZE, "buy")
        elif exits.iloc[-1]:
            logger.info(f"Sell signal detected at {datetime.now()}")
            await send_market_order(SYMBOL, LOT_SIZE, "sell")

        await asyncio.sleep(SLEEP_SECONDS)

def run_live_trading():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(live_trading_loop())
    loop.close()

def register_callback(app: Dash):
    @app.callback(
        [Output('mt5-live-status', 'children'),
         Output('mt5-live-store', 'data')],
        [Input('mt5-start-live-button', 'n_clicks'),
         Input('mt5-stop-live-button', 'n_clicks')],
        [Input('mt5-connection-store', 'data')]
    )
    def control_live_trading(start_clicks, stop_clicks, conn_data):
        global LIVE_TRADING_ACTIVE
        if not conn_data['connected']:
            logger.debug("Live trading attempted without MT5 connection")
            return "Connect to MT5 first.", {'running': False}

        if start_clicks > 0 and not LIVE_TRADING_ACTIVE:
            LIVE_TRADING_ACTIVE = True
            logger.info("Starting live trading loop")
            threading.Thread(target=run_live_trading, daemon=True).start()
            return "Live trading started.", {'running': True}
        elif stop_clicks > 0 and LIVE_TRADING_ACTIVE:
            LIVE_TRADING_ACTIVE = False
            logger.info("Stopping live trading loop")
            return "Live trading stopped.", {'running': False}
        return "Live trading status unchanged.", {'running': LIVE_TRADING_ACTIVE}