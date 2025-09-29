import MetaTrader5 as mt5
import logging

def align_and_validate(symbol, signal, qty, trigger_price):
    if not mt5.symbol_select(symbol, True):
        logging.error(f"Broker symbol {symbol} not available: {mt5.last_error()}")
        return None
    broker_info = mt5.symbol_info(symbol)
    if not broker_info:
        logging.error(f"Failed to get info for {symbol}: {mt5.last_error()}")
        return None
    logging.info(f"Broker symbol {symbol} selected. Contract size: {broker_info.trade_contract_size}, Volume step: {broker_info.volume_step}, Volume min: {broker_info.volume_min}")
    broker_price = mt5.symbol_info_tick(symbol).ask if signal == 'buy' else mt5.symbol_info_tick(symbol).bid
    contract_size = broker_info.trade_contract_size
    volume_step = broker_info.volume_step
    volume_min = broker_info.volume_min
    lots = round(qty / contract_size / volume_step) * volume_step
    lots = max(lots, volume_min)
    if not (broker_info.volume_min <= lots <= broker_info.volume_max):
        logging.error(f"Invalid lots: {lots} (min: {broker_info.volume_min}, max: {broker_info.volume_max})")
        return None
    price_rounded = round(broker_price, broker_info.digits)
    logging.info(f"Validated order: Symbol={symbol}, Signal={signal}, Lots={lots}, Price={price_rounded}")
    return {
        'symbol': symbol,
        'type': mt5.ORDER_TYPE_BUY if signal == 'buy' else mt5.ORDER_TYPE_SELL,
        'volume': lots,
        'price': price_rounded,
        'sl': price_rounded * (0.99 if signal == 'buy' else 1.01),
        'tp': price_rounded * (1.02 if signal == 'buy' else 0.98)
    }