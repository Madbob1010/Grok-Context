import sys
import os
import time
import logging
import requests
import MetaTrader5 as mt5

# Add project paths (matching main.py)
sys.path.append(r'C:\Users\Jamie\dash')

# Setup logging (matching your setup)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Telegram config (replace with your values)
TELEGRAM_TOKEN = '8451261266:AAHpXxg_DFe4fcIvd_YkLgEkpl37FEv-bRg'
CHAT_ID = '7258178672'  # From getUpdates
TELEGRAM_API_URL = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage'

def send_telegram_message(message):
    """Send a message to Telegram chat."""
    payload = {
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'  # Optional: For bold/italic formatting
    }
    try:
        response = requests.post(TELEGRAM_API_URL, json=payload)
        response.raise_for_status()
        logger.info(f"Telegram message sent: {message}")
    except requests.RequestException as e:
        logger.error(f"Failed to send Telegram message: {e}")

def monitor_trades(poll_interval=60):
    """Monitor MT5 for new positions and notify via Telegram."""
    if not mt5.initialize():
        logger.error("MT5 initialization failed")
        return

    seen_positions = set()  # Track position IDs to detect new ones
    try:
        while True:
            positions = mt5.positions_get()
            if positions is None:
                logger.error(f"Failed to get positions: {mt5.last_error()}")
                time.sleep(poll_interval)
                continue

            new_positions = []
            for pos in positions:
                pos_id = pos.ticket
                if pos_id not in seen_positions:
                    seen_positions.add(pos_id)
                    # Format notification message
                    msg = (
                        f"<b>New Trade Placed!</b>\n"
                        f"Symbol: {pos.symbol}\n"
                        f"Type: {'Buy' if pos.type == mt5.ORDER_TYPE_BUY else 'Sell'}\n"
                        f"Volume: {pos.volume}\n"
                        f"Price: {pos.price_open}\n"
                        f"SL: {pos.sl if pos.sl != 0 else 'None'}\n"
                        f"TP: {pos.tp if pos.tp != 0 else 'None'}\n"
                        f"Comment: {pos.comment}\n"
                        f"Time: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(pos.time))}"
                    )
                    new_positions.append(msg)

            if new_positions:
                for msg in new_positions:
                    send_telegram_message(msg)

            time.sleep(poll_interval)  # Poll every X seconds
    except KeyboardInterrupt:
        logger.info("Monitoring stopped by user")
    finally:
        mt5.shutdown()
        logger.info("MT5 connection closed")

if __name__ == "__main__":
    logger.info("Starting MT5 trade monitor with Telegram notifications")
    monitor_trades(poll_interval=60)  # Adjust interval as needed (seconds)