import MetaTrader5 as mt5
import logging

def align_and_validate(symbol, signal, qty, trigger_price):
    logging.info("Validating order for %s: Signal=%s, Qty=%.2f, TriggerPrice=%.2f", 
                 symbol, signal, qty, trigger_price)
    
    if not mt5.symbol_select(symbol, True):
        logging.error("Broker symbol %s not available: %s", symbol, mt5.last_error())
        return None
    
    broker_info = mt5.symbol_info(symbol)
    if not broker_info:
        logging.error("Failed to get info for %s: %s", symbol, mt5.last_error())
        return None
    
    logging.debug("Broker info for %s: ContractSize=%.2f, VolumeStep=%.2f, VolumeMin=%.2f, VolumeMax=%.2f", 
                  symbol, broker_info.trade_contract_size, broker_info.volume_step, 
                  broker_info.volume_min, broker_info.volume_max)
    
    broker_price = mt5.symbol_info_tick(symbol).ask if signal == 'buy' else mt5.symbol_info_tick(symbol).bid
    contract_size = broker_info.trade_contract_size
    volume_step = broker_info.volume_step
    volume_min = broker_info.volume_min
    
    # Calculate lots
    lots = round(qty / contract_size / volume_step) * volume_step
    lots = max(lots, volume_min)
    
    if not (broker_info.volume_min <= lots <= broker_info.volume_max):
        logging.error("Invalid lots for %s: %f (min: %f, max: %f)", 
                      symbol, lots, broker_info.volume_min, broker_info.volume_max)
        return None
    
    price_rounded = round(broker_price, broker_info.digits)
    sl = price_rounded * (0.99 if signal == 'buy' else 1.01)
    tp = price_rounded * (1.02 if signal == 'buy' else 0.98)
    
    logging.info("Validated order: Symbol=%s, Signal=%s, Lots=%.2f, Price=%.2f, SL=%.2f, TP=%.2f", 
                 symbol, signal, lots, price_rounded, sl, tp)
    
    return {
        'symbol': symbol,
        'type': mt5.ORDER_TYPE_BUY if signal == 'buy' else mt5.ORDER_TYPE_SELL,
        'volume': lots,
        'price': price_rounded,
        'sl': sl,
        'tp': tp
    }