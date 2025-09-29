import sys
import os
import subprocess
import platform
import webbrowser
import threading
import time
import logging
import pandas as pd
import asyncio
from datetime import datetime
from pathlib import Path
from flask import Flask
from dash import Dash as BaseDash, html, dcc
from dash.dependencies import Input, Output
import MetaTrader5 as mt5
import psutil
import re
from typing import Optional

sys.path.append(str(Path(__file__).parent))

try:
    from dash_app.components.layout.global_vars import (
        get_layout as get_default_layout,
        ORIGINAL_DARK, LIGHT_THEME, SOLARIZED_DARK, SOLARIZED_LIGHT, MONOKAI,
        DRACULA, NORD, GRUVBOX_DARK, GRUVBOX_LIGHT, ONE_DARK, ISAAC_THEME
    )
    from dash_app.callbacks.callbacks import register_callbacks as register_default_callbacks
    from assets.generate_custom_css import generate_css
except ImportError as e:
    print(f"Failed to import modules: {e}")
    sys.exit(1)

# Logging configuration
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logging.getLogger('watchdog').setLevel(logging.WARNING)
logging.getLogger('watchdog.observers.inotify').setLevel(logging.WARNING)

# MT5 Trading Constants
SYMBOL = "EURUSD"
TIMEFRAME = mt5.TIMEFRAME_M1
LOT_SIZE = 0.01
SLEEP_SECONDS = 60
MAX_BARS = 1000
MAX_RETRIES = 3
LIVE_TRADING_ACTIVE = False
data = pd.DataFrame(columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])

def safe_log(message):
    if platform.system() == 'Windows':
        message = re.sub(r'[^\x00-\x7F]+', '', message)
    print(message)

def kill_process_on_port(port: int, retries=3):
    system = platform.system()
    for attempt in range(1, retries + 1):
        try:
            if system in ["Linux", "Darwin"]:
                result = subprocess.run(["lsof", "-t", "-i", f":{port}"], capture_output=True, text=True)
                for pid in result.stdout.strip().splitlines():
                    if pid:
                        subprocess.run(["kill", "-9", pid])
                        safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            elif system == "Windows":
                result = subprocess.run(f"netstat -aon | findstr :{port}", shell=True, capture_output=True, text=True)
                for line in result.stdout.strip().splitlines():
                    if line:
                        pid = line.split()[-1]
                        if pid != '0':
                            subprocess.run(["taskkill", "/PID", pid, "/F"])
                            safe_log(f"Killed process {pid} on port {port} (attempt {attempt})")
            time.sleep(1)
            check = subprocess.run(f"netstat -aon | findstr :{port}" if system == "Windows" else ["lsof", "-t", "-i", f":{port}"], shell=system == "Windows", capture_output=True)
            if not check.stdout.strip():
                break
        except Exception as e:
            safe_log(f"Error killing on port {port} (attempt {attempt}): {e}")

def save_theme(theme_name: str):
    theme_file = os.path.join('assets', 'last_theme.txt')
    try:
        with open(theme_file, 'w') as f:
            f.write(theme_name)
        safe_log(f"Saved theme: {theme_name}")
    except Exception as e:
        safe_log(f"Error saving theme: {e}")

def load_theme():
    theme_file = os.path.join('assets', 'last_theme.txt')
    try:
        if os.path.exists(theme_file):
            with open(theme_file, 'r') as f:
                theme_name = f.read().strip()
                theme_map = {
                    "Original Dark": ORIGINAL_DARK,
                    "Light Theme": LIGHT_THEME,
                    "Solarized Dark": SOLARIZED_DARK,
                    "Solarized Light": SOLARIZED_LIGHT,
                    "Monokai": MONOKAI,
                    "Dracula": DRACULA,
                    "Nord": NORD,
                    "Gruvbox Dark": GRUVBOX_DARK,
                    "Gruvbox Light": GRUVBOX_LIGHT,
                    "One Dark": ONE_DARK,
                    "Isaac Theme": ISAAC_THEME,
                }
                return theme_map.get(theme_name), theme_name
        return None, None
    except Exception as e:
        safe_log(f"Error loading theme: {e}")
        return None, None

def select_style():
    styles = [
        ("Original Dark", ORIGINAL_DARK),
        ("Light Theme", LIGHT_THEME),
        ("Solarized Dark", SOLARIZED_DARK),
        ("Solarized Light", SOLARIZED_LIGHT),
        ("Monokai", MONOKAI),
        ("Dracula", DRACULA),
        ("Nord", NORD),
        ("Gruvbox Dark", GRUVBOX_DARK),
        ("Gruvbox Light", GRUVBOX_LIGHT),
        ("One Dark", ONE_DARK),
        ("Isaac Theme", ISAAC_THEME)
    ]
    last_theme, last_theme_name = load_theme()

    if last_theme and last_theme_name:
        safe_log(f"Last used theme: {last_theme_name}")
        choice = input("Enter 1 to reuse last theme, 2 to change (default 1): ").strip()
        if choice == '2':
            for i, (name, _) in enumerate(styles, 1):
                safe_log(f"{i}. {name}")
            style_choice = input("Enter 1-11 (default 1): ").strip()
            try:
                idx = int(style_choice) - 1 if style_choice else 0
                if 0 <= idx < len(styles):
                    selected_name, selected_style = styles[idx]
                    save_theme(selected_name)
                    return selected_style
            except ValueError:
                pass
            safe_log("Invalid input, using last theme")
            return last_theme
        else:
            return last_theme
    else:
        safe_log("No previous theme found. Select a style:")
        for i, (name, _) in enumerate(styles, 1):
            safe_log(f"{i}. {name}")
        choice = input("Enter 1-11 (default 1): ").strip()
        try:
            idx = int(choice) - 1 if choice else 0
            if 0 <= idx < len(styles):
                selected_name, selected_style = styles[idx]
                save_theme(selected_name)
                return selected_style
        except ValueError:
            pass
        safe_log("Invalid input, using default: Original Dark")
        save_theme("Original Dark")
        return ORIGINAL_DARK

async def connect_mt5(attempt=0, max_retries=MAX_RETRIES):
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
    if df.empty:
        logging.debug("DataFrame empty; no signals generated")
        return pd.Series([False]), pd.Series([False])
    entries = df['Close'] > df['Open']
    exits = df['Close'] < df['Open']
    logging.debug(f"Strategy signals: Entries={entries.iloc[-1]}, Exits={exits.iloc[-1]}")
    return entries, exits

async def live_trading_loop():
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
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(live_trading_loop())
    loop.close()

class CustomDash(BaseDash):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest_plot = {'type': None, 'file': None, 'figure': None}
        self.selected_style: Optional[dict] = None

# Initialize Dash app
flask_app = Flask(__name__)
app = CustomDash(__name__, server=flask_app, url_base_pathname='/dash/')

def get_mt5_layout(selected_style):
    # Map selected theme colors to MT5 layout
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

if __name__ == '__main__':
    try:
        cpu_before = psutil.cpu_percent()
        mem_before = psutil.virtual_memory().percent
        safe_log(f"Pre-start metrics: CPU {cpu_before}% | Memory {mem_before}%")
        
        # Prompt for mode selection
        mode = input("Enter 'b' for backtesting or 'l' for live trading: ").strip().lower()
        port = 8052 if mode == 'l' else 8051

        kill_process_on_port(port)

        selected_style = select_style()
        generate_css(selected_style)
        css_path = os.path.join('assets', 'custom_scrollbar.css')
        safe_log(f"CSS file {'found' if os.path.exists(css_path) else 'not found'} at {css_path}")

        app.selected_style = selected_style
        app.layout = get_mt5_layout(selected_style) if mode == 'l' else get_default_layout(selected_style)

        if mode == 'b':
            register_default_callbacks(app)

        def run_app():
            app.server.run(debug=False, port=port)
            safe_log(f"Server stopped on port {port}")

        server_thread = threading.Thread(target=run_app, daemon=False)
        server_thread.start()
        webbrowser.open(f'http://127.0.0.1:{port}/dash/')

        # Monitor resources and allow graceful shutdown
        try:
            while server_thread.is_alive():
                cpu_current = psutil.cpu_percent()
                mem_current = psutil.virtual_memory().percent
                safe_log(f"Running metrics: CPU {cpu_current}% | Memory {mem_current}%")
                time.sleep(10)
        except KeyboardInterrupt:
            safe_log("Shutting down server...")
            app.server.shutdown()
            server_thread.join()
            safe_log("Server shutdown complete")

    except Exception as e:
        safe_log(f"Error running app: {e}")
        if 'app' in locals():
            app.server.shutdown()
        sys.exit(1)