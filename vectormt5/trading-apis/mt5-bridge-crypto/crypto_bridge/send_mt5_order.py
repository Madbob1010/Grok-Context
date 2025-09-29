import MetaTrader5 as mt5
import logging

def send_mt5_order(order_params):
    logging.info("Sending order: Symbol=%s, Type=%s, Volume=%.2f, Price=%.2f, SL=%.2f, TP=%.2f", 
                 order_params['symbol'], 
                 'BUY' if order_params['type'] == mt5.ORDER_TYPE_BUY else 'SELL',
                 order_params['volume'], order_params['price'], 
                 order_params['sl'], order_params['tp'])
    
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": order_params['symbol'],
        "volume": order_params['volume'],
        "type": order_params['type'],
        "price": order_params['price'],
        "sl": order_params['sl'],
        "tp": order_params['tp'],
        "deviation": 10,
        "magic": 123456,
        "comment": "Cross-Provider Trade",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC
    }
    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        logging.error("Order failed: %s, MT5 error: %s", result.comment, mt5.last_error())
        return False
    
    logging.info("Order placed successfully: OrderID=%d, Symbol=%s, Volume=%.2f, Price=%.2f", 
                 result.order, order_params['symbol'], order_params['volume'], order_params['price'])
    return True