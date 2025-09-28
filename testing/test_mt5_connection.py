import MetaTrader5 as mt5
import time
import sys
import os
import itertools
import socket
import ctypes
import logging
import traceback
from datetime import datetime, timezone, timedelta

# Setup comprehensive logging (append for continuity)
LOG_FILE = "logs/mt5_debug.log"
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(module)s:%(lineno)d %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, mode='a'),
        logging.StreamHandler(sys.stdout)
    ]
)

def debug_trace(msg):
    logging.debug(msg)
    logging.debug(traceback.format_exc())

# Credentials (use uppercase for constants)
LOGIN, PASSWORD, SERVER = 846788, "Hw7#ApmFfxlJ8P", "Coinexx-Demo"

# Full path to your MT5 terminal
TERMINAL_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"
TERMINAL_DIR = os.path.dirname(TERMINAL_PATH)

def check_network():
    """Check basic network connectivity."""
    try:
        logging.info("Checking network connectivity to 8.8.8.8:53")
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        logging.info("Network connectivity OK")
        return True
    except OSError as e:
        logging.error(f"Network connectivity failed: {e}")
        debug_trace("Network check failed")
        return False

def show_progress(message, duration=None):
    """
    Display a spinning progress bar for a given message and duration.
    Args:
        message (str): Message to display with the progress bar
        duration (float, optional): Time to show the progress bar (in seconds)
    """
    spinner = itertools.cycle(['|', '/', '-', '\\'])
    print(f"{message} [", end="", flush=True)
    if duration:
        end_time = time.time() + duration
        while time.time() < end_time:
            print(f"\b{next(spinner)}", end="", flush=True)
            time.sleep(0.1)
        print("\b]", flush=True)
    else:
        return spinner

def list_available_servers():
    """List available servers in MT5 terminal (post-init; no full API scan)."""
    try:
        logging.info("Initializing MT5 for server check")
        if not mt5.initialize(path=TERMINAL_PATH, timeout=30000):
            logging.error(f"Failed to initialize MT5 for server check: {mt5.last_error()}")
            return []
        terminal_info = mt5.terminal_info()
        servers = [terminal_info.server] if terminal_info and terminal_info.server else []
        logging.info(f"Available servers: {servers}")
        print(terminal_info.servers)  # Log servers for verification
        if not servers:
            print("⚠️ Empty servers—scan in MT5 (Ctrl+O > Server > Scan) and retry.")
        mt5.shutdown()
        return servers
    except Exception as e:
        logging.error(f"Exception in list_available_servers: {e}")
        debug_trace("list_available_servers failed")
        return []

def test_mt5(login, password, server, retries=3):
    """
    Test MT5 connection, fetch BTCUSD tick (with time conversion), and trade execution.
    Args:
        login (int): MT5 account login number
        password (str): MT5 account password
        server (str): MT5 server name
        retries (int): Number of connection attempts
    Returns:
        bool: True if all tests succeed, False otherwise
    """
    logging.info("Starting MT5 connection test")
    # Verify terminal path exists
    if not os.path.exists(TERMINAL_PATH):
        logging.error(f"MT5 terminal not found at {TERMINAL_PATH}")
        print(f"❌ MT5 terminal not found at {TERMINAL_PATH}")
        return False

    # Check network connectivity
    print("🌐 Checking network connectivity...", end="", flush=True)
    show_progress("", 1)
    if not check_network():
        print("❌ No network connection. Please check your internet.")
        return False
    print("✅")

    # Verify server name
    print("🔍 Verifying server name...", end="", flush=True)
    show_progress("", 0.5)
    servers = list_available_servers()
    if servers and server not in servers:
        logging.error(f"Server '{server}' not found. Available servers: {servers}")
        print(f"❌ Server '{server}' not found. Available servers: {servers}")
        return False
    print("✅")

    success_count = 0
    for i in range(retries):
        logging.info(f"Attempt {i+1}/{retries} to connect to MT5")
        print(f"\n🔄 Attempt {i+1}/{retries}...")
        # Shutdown with progress
        print("🛑 Shutting down MT5... [", end="", flush=True)
        try:
            mt5.shutdown()
            logging.debug("MT5 shutdown called")
        except Exception as e:
            logging.error(f"Error during MT5 shutdown: {e}")
            debug_trace("MT5 shutdown failed")
        time.sleep(2**i)  # Exponential backoff
        print("\b] ✅", flush=True)

        # Change dir
        try:
            os.chdir(TERMINAL_DIR)
            logging.debug(f"Changed working directory to {TERMINAL_DIR}")
        except OSError as e:
            logging.error(f"Failed to change directory to {TERMINAL_DIR}: {e}")
            debug_trace("chdir failed")
            print(f"❌ Failed to change directory to {TERMINAL_DIR}: {e}")
            continue

        # Initialize with credentials (avoids hangs)
        print("📦 Initializing MT5...", end="", flush=True)
        show_progress("", 2)
        try:
            if not mt5.initialize(path=TERMINAL_PATH, login=login, password=password, server=server, timeout=60000):
                logging.error(f"MT5 initialize failed: {mt5.last_error()}")
                print("❌", mt5.last_error())
                continue
            logging.info("MT5 initialized successfully")
        except Exception as e:
            logging.error(f"Exception during MT5 initialize: {e}")
            debug_trace("MT5 initialize failed")
            print("❌ Exception during MT5 initialize")
            continue
        print("✅")

        # Login status (redundant post-init with creds, but check)
        print("🔎 Checking login status...", end="", flush=True)
        show_progress("", 0.5)
        try:
            current_account = mt5.account_info()
            if current_account and current_account.login == login:
                logging.info(f"Already logged in as {current_account.login}. Proceeding.")
                print(f"✅ Already logged in as {current_account.login}")
            else:
                logging.error("Login mismatch post-init")
                print("❌ Login mismatch")
                continue
        except Exception as e:
            logging.error(f"Exception during login check: {e}")
            debug_trace("Login check failed")
            print("❌ Exception during login check")
            continue

        # Connection check with ping metric
        print("📡 Checking connection...", end="", flush=True)
        show_progress("", 0.5)
        try:
            term, acct = mt5.terminal_info(), mt5.account_info()
            logging.debug(f"Terminal info: {term}")
            logging.debug(f"Account info: {acct}")
            if not (term and term.connected and acct):
                logging.error("Connection failed")
                print("❌ Connection failed")
                continue
            ping_ms = term.ping_last / 1000  # Convert to ms
            logging.info(f"Connected: {acct.name}, Balance: {acct.balance}, Ping: {ping_ms:.2f} ms")
            print(f"✅ {acct.name}, Balance: {acct.balance}, Ping: {ping_ms:.2f} ms")
        except Exception as e:
            logging.error(f"Exception during connection check: {e}")
            debug_trace("Connection check failed")
            print("❌ Exception during connection check")
            continue

        # Select BTCUSD
        print("📈 Selecting BTCUSD...", end="", flush=True)
        show_progress("", 0.5)
        try:
            if not mt5.symbol_select("BTCUSD", True):
                logging.error(f"BTCUSD select failed: {mt5.last_error()}")
                print("❌ BTCUSD select failed", mt5.last_error())
                continue
            logging.info("BTCUSD selected")
        except Exception as e:
            logging.error(f"Exception during symbol select: {e}")
            debug_trace("Symbol select failed")
            print("❌ Exception during symbol select")
            continue

        # Fetch tick with time conversion
        print("📈 Fetching BTCUSD tick...", end="", flush=True)
        show_progress("", 1)
        try:
            tick = mt5.symbol_info_tick("BTCUSD")
            logging.debug(f"BTCUSD tick: {tick}")
            if tick:
                mt5_time_utc = datetime.fromtimestamp(tick.time, tz=timezone.utc)
                mt5_time_adt = mt5_time_utc.astimezone(timezone(timedelta(hours=-3)))  # ADT offset
                logging.info(f"BTCUSD tick fetched, UTC: {mt5_time_utc}, ADT: {mt5_time_adt}")
                print(f"✅ UTC: {mt5_time_utc}, ADT: {mt5_time_adt}")
            else:
                logging.error(f"Tick fetch failed: {mt5.last_error()}")
                print("❌", mt5.last_error())
        except Exception as e:
            logging.error(f"Exception during tick fetch: {e}")
            debug_trace("Tick fetch failed")
            print("❌ Exception during tick fetch")

        # Test trade (quant: log retcode metric)
        print("💹 Testing trade execution...", end="", flush=True)
        show_progress("", 2)
        try:
            lot = 0.1
            symbol = "BTCUSD"
            price = mt5.symbol_info_tick(symbol).ask
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": mt5.ORDER_TYPE_BUY,
                "price": price,
                "sl": price - 1000,
                "tp": price + 1000,
                "deviation": 20,
                "magic": 123456,
                "comment": "Python test",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            result = mt5.order_send(request)
            logging.info(f"Trade result: {result}, Retcode: {result.retcode if result else 'N/A'}")
            print(f"✅ Retcode: {result.retcode if result else 'N/A'} (0=success)")
            if result and result.retcode != mt5.TRADE_RETCODE_DONE:
                logging.error(f"Trade failed: {mt5.last_error()}")
                print(f"⚠️ Trade failed, error: {mt5.last_error()}")
        except Exception as e:
            logging.error(f"Exception during trade: {e}")
            debug_trace("Trade failed")
            print("❌ Exception during trade")

        success_count += 1

    success_rate = (success_count / retries) * 100
    logging.info(f"Success rate: {success_rate:.2f}% over {retries} attempts")
    print(f"📊 Success rate: {success_rate:.2f}%")
    return success_count == retries  # Full success for live readiness

if __name__ == "__main__":
    logging.info("Script started")
    if os.name == 'nt':
        try:
            if not ctypes.windll.shell32.IsUserAnAdmin():
                logging.warning("Not running as admin")
                print("⚠️ Run as admin for full access.")
        except Exception as e:
            logging.error(f"Admin check failed: {e}")
            debug_trace("Admin check failed")

    try:
        if test_mt5(LOGIN, PASSWORD, SERVER):
            logging.info("MT5 live, BTCUSD loaded, trade ready.")
            print("🚀 MT5 live and ready for quant trading.")
        else:
            logging.error("MT5 failed. Exiting.")
            print("❌ MT5 failed. Exiting.")
            sys.exit(1)
    except Exception as e:
        logging.critical(f"Fatal error: {e}")
        debug_trace("Fatal error")
        print("❌ Fatal error. Exiting.")
        sys.exit(1)

    # Shutdown
    print("🛑 Shutting down MT5...", end="", flush=True)
    show_progress("", 0.5)
    try:
        mt5.shutdown()
        logging.info("Shutdown success")
        print("✅ Shutdown success")
    except Exception as e:
        logging.error(f"Shutdown failed: {e}")
        debug_trace("Shutdown failed")
        print(f"❌ Shutdown failed: {e}")