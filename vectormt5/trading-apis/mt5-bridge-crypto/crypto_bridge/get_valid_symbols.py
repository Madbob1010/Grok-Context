import MetaTrader5 as mt5
import logging
logging.getLogger('numba').setLevel(logging.WARNING)
def get_valid_symbols():
    try:
        symbols = mt5.symbols_get()
        if not symbols:
            logging.error(f"Failed to fetch MT5 symbols: {mt5.last_error()}")
            return set()
        valid_symbols = {s.name for s in symbols}
        logging.info(f"Valid MT5 symbols fetched: {len(valid_symbols)} symbols")
        logging.debug(f"All available symbols: {', '.join(sorted(list(valid_symbols))[:10])}...")
        return valid_symbols
    except Exception as e:
        logging.error(f'Error fetching MT5 symbols: {e}')
        return set()