import logging
import os

from trading_bot.backtest.backtester.styled_formatter import StyledFormatter

def setup_logging(data_dir: str, log_level: str = "INFO"):
    """Configure logging with file and stream handlers."""
    os.makedirs(data_dir, exist_ok=True)

    formatter = StyledFormatter('%(message)s')

    logger = logging.getLogger()
    logger.handlers.clear()
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(os.path.join(data_dir, 'backtest.log'))
    file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
