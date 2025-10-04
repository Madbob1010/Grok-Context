import sys
import os
import time
import logging
import requests
import MetaTrader5 as mt5

# Add project paths (matching your setup for Windows 11)
sys.path.append(r'C:\Users\Jamie\dash')

# Setup logging (matching your setup, outputs to console and file for Windows 11)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(r'C:\Users\Jamie\dash\trade_monitor.log'),  # Log file for debugging
        logging.StreamHandler()  # Console output
    ]
)
logger = logging.getLogger(__name__)

# Telegram config (replace with your values)
TELEGRAM_TOKEN = '8451261266:AAHpXxg_DFe4fcIvd_YkLgEkpl37FEv-bRg'
CHAT_ID = '7258178672'
TELEGRAM_API_URL = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage'

def send_telegram_message(message):
    """Send a message to Telegram chat."""
    payload = {
        'chat_id': CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'
    }
    try:
        response = requests.post(TELEGRAM_API_URL, json=payload)
        response.raise_for_status()
        logger.info(f"Telegram message sent: {message[:50]}...")  # Truncate for log readability
    except requests.RequestException as e:
        logger.error(f"Failed to send Telegram message: {e}")

def calculate_gain_loss(position, close_price):
    """Calculate percentage gain/loss for a closed trade."""
    try:
        open_price = position.price_open
        volume = position.volume
        tick_size = mt5.symbol_info(position.symbol).trade_tick_size
        if not tick_size:
            logger.error(f"Failed to get tick size for {position.symbol}")
            return 0.0

        # Calculate profit in points and convert to percentage
        if position.type == mt5.ORDER_TYPE_BUY:
            points = (close_price - open_price) / tick_size
        else:  # Sell
            points = (open_price - close_price) / tick_size
        profit = points * tick_size * volume
        investment = open_price * volume
        if investment == 0:
            return 0.0
        percentage = (profit / investment) * 100
        return round(percentage, 2)
    except Exception as e:
        logger.error(f"Error calculating gain/loss for {position.symbol}: {e}")
        return 0.0

def monitor_trades(poll_interval=60):
    """Monitor MT5 for new and closed positions, notify via Telegram."""
    if not mt5.initialize():
        logger.error(f"MT5 initialization failed: {mt5.last_error()}")
        return

    seen_positions = {}  # Track position IDs and their open details
    try:
        while True:
            # Get current open positions
            positions = mt5.positions_get()
            if positions is None:
                logger.error(f"Failed to get positions: {mt5.last_error()}")
                time.sleep(poll_interval)
                continue

            current_position_ids = {pos.ticket for pos in positions}

            # Check for new positions
            for pos in positions:
                pos_id = pos.ticket
                if pos_id not in seen_positions:
                    seen_positions[pos_id] = pos  # Store position details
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
                    send_telegram_message(msg)

            # Check for closed positions
            closed_positions = [pid for pid in seen_positions if pid not in current_position_ids]
            for pos_id in closed_positions:
                pos = seen_positions[pos_id]
                # Get current market price for gain/loss calculation
                symbol_info = mt5.symbol_info_tick(pos.symbol)
                if not symbol_info:
                    logger.error(f"Failed to get symbol info for {pos.symbol}")
                    close_price = pos.price_open  # Fallback
                else:
                    close_price = symbol_info.bid if pos.type == mt5.ORDER_TYPE_BUY else symbol_info.ask

                gain_loss = calculate_gain_loss(pos, close_price)
                msg = (
                    f"<b>Trade Closed!</b>\n"
                    f"Symbol: {pos.symbol}\n"
                    f"Type: {'Buy' if pos.type == mt5.ORDER_TYPE_BUY else 'Sell'}\n"
                    f"Volume: {pos.volume}\n"
                    f"Open Price: {pos.price_open}\n"
                    f"Close Price: {close_price}\n"
                    f"Gain/Loss: {gain_loss:+.2f}%\n"
                    f"Comment: {pos.comment}\n"
                    f"Close Time: {time.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                send_telegram_message(msg)
                del seen_positions[pos_id]  # Remove closed position

            time.sleep(poll_interval)
    except KeyboardInterrupt:
        logger.info("Monitoring stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
    finally:
        mt5.shutdown()
        logger.info("MT5 connection closed")

if __name__ == "__main__":
    logger.info("Starting MT5 trade monitor with Telegram notifications")
    monitor_trades(poll_interval=60)  # 60s interval for entries and exits