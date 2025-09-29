import MetaTrader5 as mt5
import logging

def send_mt5_order(order_params):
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
        logging.error(f"Order failed: {result.comment}, MT5 error: {mt5.last_error()}")
        return False
    logging.info(f"Order placed: {result.order}, Symbol: {order_params['symbol']}, Volume: {order_params['volume']}, Price: {order_params['price']}")
    return True