import os
import logging
logging.getLogger('numba').setLevel(logging.WARNING)
def setup_logging(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(f'{log_dir}/crypto_bridge.log', mode='a'),
            logging.StreamHandler()
        ]
    )
    logging.info("Logging initialized with level: %s", log_level)