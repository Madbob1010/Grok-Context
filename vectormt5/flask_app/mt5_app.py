import logging
import pandas as pd
import asyncio
import threading
import time
from datetime import datetime
from flask import Flask
from dash import Dash, html, dcc
from dash.dependencies import Input, Output
import MetaTrader5 as mt5

# Logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logging.getLogger('watchdog').setLevel(logging.WARNING)
logging.getLogger('watchdog.observers.inotify').setLevel(logging.WARNING)

# Initialize Flask and Dash
flask_app = Flask(__name__)
app = Dash(__name__, server=flask_app, url_base_pathname='/dash/')
app.selected_style = None  # Placeholder for theme from main.py

# MT5 Trading Constants
SYMBOL = "EURUSD"
TIMEFRAME = mt5.TIMEFRAME_M1
LOT_SIZE = 0.01
SLEEP_SECONDS = 60
MAX_BARS = 1000
MAX_RETRIES = 3
LIVE_TRADING_ACTIVE = False
data = pd.DataFrame(columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])

async def connect_mt5(attempt=0, max_retries=MAX_RETRIES):
    """Connect to MetaTrader 5 with retry logic."""
    if attempt >= max_retries:
        logging.error("Max reconnections reached")
        return False
    mt5.shutdown()
    await asyncio.sleep(2 ** attempt)
    if not mt5.initialize(login=846788, password="Hw7#ApmFfxlJ8P", server="Coinexx-demo", timeout=10000):
        logging.error(f"MT5 initialization failed: {mt5.last_error()}")
        return await connect_mt5(attempt + 1)
    if not mt5.terminal_info().connected:
        logging.error("MT5 terminal not connected")
        mt5.shutdown()
        return False
    logging.info("Connected to MT5")
    return True

def fetch_latest_bars(symbol, timeframe, count=1):
    """Fetch latest price bars from MT5."""
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
    if rates is None or len(rates) == 0:
        logging.error(f"Failed to fetch rates: {mt5.last_error()}")
        return None
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.rename(columns={
        'time': 'Timestamp', 'open': 'Open', 'high': 'High',
        'low': 'Low', 'close': 'Close', 'tick_volume': 'Volume'
    }, inplace=True)
    df.set_index('Timestamp', inplace=True)
    return df[['Open', 'High', 'Low', 'Close', 'Volume']]

async def send_market_order(symbol, lot, action):
    """Send a market order to MT5."""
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
                "type_filling": mt5.ORDER_FILLING_IOC
            }

            logging.debug(f"Sending trade request: {request}")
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

def your_strategy(df):
    """Simple trading strategy based on price movement."""
    if df.empty:
        logging.debug("DataFrame empty; no signals generated")
        return pd.Series([False]), pd.Series([False])
    entries = df['Close'] > df['Open']
    exits = df['Close'] < df['Open']
    logging.debug(f"Strategy signals: Entries={entries.iloc[-1]}, Exits={exits.iloc[-1]}")
    return entries, exits

async def live_trading_loop():
    """Run the live trading loop for MT5."""
    global LIVE_TRADING_ACTIVE, data
    while LIVE_TRADING_ACTIVE:
        positions = mt5.positions_get(symbol=SYMBOL)
        if positions and len(positions) > 0:
            logging.info("Position already open; skipping trade")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

        new_bars = await asyncio.to_thread(fetch_latest_bars, SYMBOL, TIMEFRAME, 1)
        if new_bars is None:
            logging.warning("No new bars; retrying")
            await asyncio.sleep(SLEEP_SECONDS)
            continue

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

def run_live_trading():
    """Run the live trading loop in a new event loop."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(live_trading_loop())
    loop.close()

def get_mt5_layout(selected_style):
    """Generate MT5 Dash layout with dynamic theme."""
    COLORS = {
        'background': selected_style.get('background', '#1A1A1A'),
        'text': selected_style.get('text', '#FFFFFF'),
        'accent': selected_style.get('accent', '#2C2C2C'),
        'border': selected_style.get('border', '1px solid #FFFFFF')
    }
    button_style = {
        'fontSize': '18px', 'padding': '12px 24px', 'backgroundColor': '#1abc9c',
        'color': 'white', 'border': 'none', 'borderRadius': '6px', 'cursor': 'pointer',
        'boxShadow': '0 4px 8px rgba(0, 0, 0, 0.2)', 'transition': 'background-color 0.3s ease'
    }
    input_style = {
        'width': '60%', 'padding': '10px', 'border': COLORS['border'],
        'borderRadius': '6px', 'backgroundColor': COLORS['accent'],
        'color': COLORS['text'], 'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)', 'marginBottom': '12px'
    }
    dropdown_style = {
        'width': '60%', 'padding': '10px', 'border': COLORS['border'],
        'borderRadius': '6px', 'backgroundColor': COLORS['accent'],
        'color': COLORS['text'], 'fontSize': '16px',
        'boxShadow': '0 2px 6px rgba(0,0,0,0.1)', 'marginBottom': '12px'
    }

    return html.Div([
        html.H3("📈 MT5 Trading Panel", style={'color': COLORS['text']}),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Connect to MetaTrader 5", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Account Number:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(id='mt5-account-input', type='number', value=846788, style=input_style),
            html.Label("Password:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(id='mt5-password-input', type='password', value="Hw7#ApmFfxlJ8P", style=input_style),
            html.Label("Server:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(id='mt5-server-input', type='text', value="Coinexx-demo", style=input_style),
            html.Button('🔗 Connect to MT5', id='mt5-connect-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(id="loading-mt5-connect", type="default", children=[html.Div(id='mt5-connect-status', style={'color': COLORS['text'], 'marginTop': '10px'})]),
            dcc.Store(id='mt5-connection-store', data={'connected': False, 'account': None, 'password': None, 'server': None})
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Account Information", style={'color': COLORS['text']}),
        html.Div(id='mt5-account-info', style={'color': COLORS['text'], 'margin': '10px 0', 'fontFamily': 'monospace'}),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Place Trade", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Symbol:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(id='mt5-symbol-input', type='text', value='EURUSD', style=input_style),
            html.Label("Trade Type:", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Dropdown(id='mt5-trade-type', options=[{'label': 'Buy', 'value': 'buy'}, {'label': 'Sell', 'value': 'sell'}], value='buy', style=dropdown_style),
            html.Label("Volume (Lots):", style={'color': COLORS['text'], 'display': 'block', 'marginTop': '10px'}),
            dcc.Input(id='mt5-volume-input', type='number', value=0.01, min=0.01, step=0.01, style=input_style),
            html.Button('📊 Place Trade', id='mt5-trade-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(id="loading-mt5-trade", type="default", children=[html.Div(id='mt5-trade-status', style={'color': COLORS['text'], 'marginTop': '10px'})])
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Close Trade", style={'color': COLORS['text']}),
        html.Div([
            html.Label("Ticket Number:", style={'color': COLORS['text'], 'display': 'block'}),
            dcc.Input(id='mt5-close-ticket', type='number', placeholder='Ticket to Close', style=input_style),
            html.Button('❌ Close Trade', id='mt5-close-button', n_clicks=0, style={**button_style, 'marginTop': '10px'}),
            dcc.Loading(id="loading-mt5-close", type="default", children=[html.Div(id='mt5-close-status', style={'color': COLORS['text'], 'marginTop': '10px'})])
        ]),
        html.Hr(style={'borderColor': COLORS['border']}),
        html.H4("Live Trading", style={'color': COLORS['text']}),
        html.Div([
            html.Button('▶ Start Live Trading', id='mt5-start-live-button', n_clicks=0, style={**button_style, 'marginRight': '10px'}),
            html.Button('⏹ Stop Live Trading', id='mt5-stop-live-button', n_clicks=0, style=button_style),
            dcc.Loading(id="loading-mt5-live", type="default", children=[html.Div(id='mt5-live-status', style={'color': COLORS['text'], 'marginTop': '10px'})]),
            dcc.Store(id='mt5-live-store', data={'running': False})
        ])
    ], style={
        'backgroundColor': COLORS['background'], 'padding': '20px', 'margin': '0',
        'border': COLORS['border'], 'width': '100%', 'boxSizing': 'border-box',
        'overflowY': 'auto', 'scrollbarWidth': 'thin',
        'scrollbarColor': f'{COLORS["accent"]} {COLORS["background"]}'
    })

# MT5 Callbacks
@app.callback(
    [Output('mt5-connect-status', 'children'),
     Output('mt5-connection-store', 'data'),
     Output('mt5-account-info', 'children')],
    [Input('mt5-connect-button', 'n_clicks')],
    [Input('mt5-account-input', 'value'),
     Input('mt5-password-input', 'value'),
     Input('mt5-server-input', 'value')]
)
def connect_to_mt5(n_clicks, account, password, server):
    """Handle MT5 connection callback."""
    if n_clicks == 0:
        return "Not connected.", {'connected': False, 'account': None, 'password': None, 'server': None}, ""
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    connected = loop.run_until_complete(connect_mt5())
    loop.close()

    if not connected:
        return "Connection failed.", {'connected': False, 'account': account, 'password': password, 'server': server}, ""
    
    account_info = mt5.account_info()
    if account_info:
        info = (f"Account: {account_info.login}\n"
                f"Balance: {account_info.balance}\n"
                f"Equity: {account_info.equity}\n"
                f"Margin: {account_info.margin}")
    else:
        info = "Failed to retrieve account info."
    
    return "Connected to MT5.", {'connected': True, 'account': account, 'password': password, 'server': server}, info

@app.callback(
    [Output('mt5-trade-status', 'children')],
    [Input('mt5-trade-button', 'n_clicks')],
    [Input('mt5-symbol-input', 'value'),
     Input('mt5-trade-type', 'value'),
     Input('mt5-volume-input', 'value'),
     Input('mt5-connection-store', 'data')]
)
def place_trade(n_clicks, symbol, trade_type, volume, conn_data):
    """Handle trade placement callback."""
    if n_clicks == 0 or not conn_data['connected']:
        return ["Connect to MT5 first."]

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    success = loop.run_until_complete(send_market_order(symbol, volume, trade_type))
    loop.close()
    
    return ["Trade placed successfully." if success else "Failed to place trade."]

@app.callback(
    [Output('mt5-close-status', 'children')],
    [Input('mt5-close-button', 'n_clicks')],
    [Input('mt5-close-ticket', 'value'),
     Input('mt5-connection-store', 'data')]
)
def close_trade(n_clicks, ticket, conn_data):
    """Handle trade closure callback."""
    if n_clicks == 0 or not conn_data['connected']:
        return ["Connect to MT5 first."]
    
    try:
        position = mt5.positions_get(ticket=ticket)
        if not position:
            return ["Position not found."]
        
        position = position[0]
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "position": ticket,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": mt5.ORDER_TYPE_SELL if position.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY,
            "price": mt5.symbol_info_tick(position.symbol).bid if position.type == mt5.ORDER_TYPE_BUY else mt5.symbol_info_tick(position.symbol).ask,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC
        }
        result = mt5.order_send(request)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            return ["Trade closed successfully."]
        return [f"Failed to close trade: {result.comment}"]
    except Exception as e:
        return [f"Error closing trade: {e}"]

@app.callback(
    [Output('mt5-live-status', 'children'),
     Output('mt5-live-store', 'data')],
    [Input('mt5-start-live-button', 'n_clicks'),
     Input('mt5-stop-live-button', 'n_clicks')],
    [Input('mt5-connection-store', 'data')]
)
def control_live_trading(start_clicks, stop_clicks, conn_data):
    """Control live trading loop."""
    global LIVE_TRADING_ACTIVE
    if not conn_data['connected']:
        logging.debug("Live trading attempted without MT5 connection")
        return "Connect to MT5 first.", {'running': False}

    if start_clicks > 0 and not LIVE_TRADING_ACTIVE:
        LIVE_TRADING_ACTIVE = True
        logging.info("Starting live trading loop")
        threading.Thread(target=run_live_trading, daemon=True).start()
        return "Live trading started.", {'running': True}
    elif stop_clicks > 0 and LIVE_TRADING_ACTIVE:
        LIVE_TRADING_ACTIVE = False
        logging.info("Stopping live trading loop")
        return "Live trading stopped.", {'running': False}
    return "Live trading status unchanged.", {'running': LIVE_TRADING_ACTIVE}