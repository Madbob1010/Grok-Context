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
LOGIN, PASSWORD, SERVER = 5040629399, 'Yg!u3rLs', 'MetaQuotes-Demo'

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
    """List available servers in MT5 terminal."""
    try:
        logging.info("Initializing MT5 for server check")
        if not mt5.initialize(path=TERMINAL_PATH):
            logging.error(f"Failed to initialize MT5 for server check: {mt5.last_error()}")
            return []
        account_info = mt5.account_info()
        servers = [account_info.server] if account_info and account_info.server else []
        logging.info(f"Available servers: {servers}")
        mt5.shutdown()
        return servers
    except Exception as e:
        logging.error(f"Exception in list_available_servers: {e}")
        debug_trace("list_available_servers failed")
        return []

def test_mt5(login, password, server, retries=3):
    """
    Test MT5 connection and fetch BTCUSD tick data.
    Args:
        login (int): MT5 account login number
        password (str): MT5 account password
        server (str): MT5 server name
        retries (int): Number of connection attempts
    Returns:
        bool: True if connection and tick fetch succeed, False otherwise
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

    for i in range(retries):
        logging.info(f"Attempt {i+1}/{retries} to connect to MT5")
        print(f"\n🔄 Attempt {i+1}/{retries}...")
        # Show progress for shutdown and backoff
        spinner = itertools.cycle(['|', '/', '-', '\\'])
        print("🛑 Shutting down MT5... [", end="", flush=True)
        try:
            mt5.shutdown()
            logging.debug("MT5 shutdown called")
        except Exception as e:
            logging.error(f"Error during MT5 shutdown: {e}")
            debug_trace("MT5 shutdown failed")
        print(f"\b{next(spinner)}", end="", flush=True)
        time.sleep(2**i)  # Exponential backoff
        print("\b] ✅", flush=True)

        # Change working directory to MT5 folder
        try:
            os.chdir(TERMINAL_DIR)
            logging.debug(f"Changed working directory to {TERMINAL_DIR}")
        except OSError as e:
            logging.error(f"Failed to change directory to {TERMINAL_DIR}: {e}")
            debug_trace("chdir failed")
            print(f"❌ Failed to change directory to {TERMINAL_DIR}: {e}")
            continue

        # Initialize MT5 with progress bar
        print("📦 Initializing MT5...", end="", flush=True)
        show_progress("", 2)
        try:
            if not mt5.initialize(path=TERMINAL_PATH):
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

        # Check current login status
        print("🔎 Checking login status...", end="", flush=True)
        show_progress("", 0.5)
        try:
            current_account = mt5.account_info()
            if current_account and current_account.login == login:
                logging.info(f"Already logged in as {current_account.login}. Proceeding with existing session.")
                print(f"✅ Already logged in as {current_account.login}")
            else:
                # Login with provided credentials
                print("🔐 Logging in...", end="", flush=True)
                show_progress("", 3)
                try:
                    if not mt5.login(login, password, server, timeout=30000):
                        error_code, error_msg = mt5.last_error()
                        logging.error(f"Login failed. Error code: {error_code}, Message: {error_msg}")
                        print(f"❌ Login failed. Error code: {error_code}, Message: {error_msg}")
                        continue
                    logging.info("MT5 login successful")
                    print("✅")
                except Exception as e:
                    logging.error(f"Exception during MT5 login: {e}")
                    debug_trace("MT5 login failed")
                    print("❌ Exception during MT5 login")
                    continue
        except Exception as e:
            logging.error(f"Exception during login status check: {e}")
            debug_trace("Login status check failed")
            print("❌ Exception during login status check")
            continue

        # Check connection with progress bar
        print("📡 Checking connection...", end="", flush=True)
        show_progress("", 0.5)
        try:
            term, acct = mt5.terminal_info(), mt5.account_info()
            logging.debug(f"Terminal info: {term}")
            logging.debug(f"Account info: {acct}")
            if not (term and term.connected and acct):
                logging.error("Connection failed: terminal or account info missing")
                print("❌ Connection failed")
                continue
            logging.info(f"Connected: {acct.name}, Balance: {acct.balance}")
            print(f"✅ {acct.name}, Balance: {acct.balance}")
        except Exception as e:
            logging.error(f"Exception during connection check: {e}")
            debug_trace("Connection check failed")
            print("❌ Exception during connection check")
            continue

        # Ensure BTCUSD is available and selected
        print("📈 Selecting BTCUSD...", end="", flush=True)
        show_progress("", 0.5)
        try:
            if not mt5.symbol_select("BTCUSD", True):
                logging.error(f"BTCUSD symbol not found or could not be selected: {mt5.last_error()}")
                print("❌ BTCUSD symbol not found or could not be selected.", mt5.last_error())
                continue
            logging.info("BTCUSD symbol selected")
        except Exception as e:
            logging.error(f"Exception during symbol selection: {e}")
            debug_trace("Symbol selection failed")
            print("❌ Exception during symbol selection")
            continue

        # Fetch BTCUSD tick with progress bar
        print("📈 Fetching BTCUSD tick...", end="", flush=True)
        show_progress("", 1)
        try:
            tick = mt5.symbol_info_tick("BTCUSD")
            logging.debug(f"BTCUSD tick: {tick}")
            if tick:
                logging.info(f"BTCUSD tick fetched, server time: {tick.time}")
                print(f"✅ Server time: {tick.time}")
                # Market readiness checks
                symbol_info = mt5.symbol_info("BTCUSD")
                term = mt5.terminal_info()
                current_time = datetime.fromtimestamp(tick.time, tz=timezone.utc)
                is_trade_allowed = term.trade_allowed and symbol_info.trade_mode == mt5.SYMBOL_TRADE_MODE_FULL
                is_market_open = (symbol_info.session_close > symbol_info.session_open) and (current_time.timestamp() >= symbol_info.session_open and current_time.timestamp() <= symbol_info.session_close)
                if is_trade_allowed and is_market_open:
                    logging.info("Market readiness checks passed")
                    print("🚀 Ready for live-trading")
                else:
                    logging.warning("Market not ready: Trade allowed? %s, Market open? %s", is_trade_allowed, is_market_open)
                    print("⚠️ Not ready for live-trading: Check trade allowed and market open status")
            else:
                logging.error(f"Failed to fetch BTCUSD tick: {mt5.last_error()}")
                print("❌", mt5.last_error())
        except Exception as e:
            logging.error(f"Exception during tick fetch: {e}")
            debug_trace("Tick fetch failed")
            print("❌ Exception during tick fetch")

    logging.error("All attempts to connect to MT5 failed")
    print("\n❌ All attempts failed.")
    return False

if __name__ == "__main__":
    logging.info("Script started")
    # Suggest running as administrator for Windows 11
    if os.name == 'nt':
        try:
            if not ctypes.windll.shell32.IsUserAnAdmin():
                logging.warning("Not running as administrator")
                print("⚠️ Consider running this script as administrator to avoid permission issues.")
        except Exception as e:
            logging.error(f"Failed to check admin status: {e}")
            debug_trace("Admin check failed")

    try:
        if test_mt5(LOGIN, PASSWORD, SERVER):
            logging.info("MT5 is live and BTCUSD is loaded.")
            print("🚀 MT5 is live and BTCUSD is loaded.")
        else:
            logging.error("MT5 connection failed. Exiting.")
            print("❌ MT5 connection failed. Exiting.")
            sys.exit(1)
    except Exception as e:
        logging.critical(f"Fatal error in main: {e}")
        debug_trace("Fatal error in main")
        print("❌ Fatal error. Exiting.")
        sys.exit(1)
    
    # Clean up with progress bar
    print("🛑 Shutting down MT5...", end="", flush=True)
    show_progress("", 0.5)
    try:
        mt5.shutdown()
        logging.info("MT5 shutdown successfully")
        print("✅ MT5 shutdown successfully")
    except Exception as e:
        logging.error(f"Failed to shutdown MT5: {e}")
        debug_trace("Shutdown failed")
        print(f"❌ Failed to shutdown MT5: {e}")