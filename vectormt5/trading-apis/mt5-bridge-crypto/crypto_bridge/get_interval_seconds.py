VALID_INTERVALS = ['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '8h', '12h', '1d', '3d', '1w', '1M']

def get_interval_seconds(interval):
    if interval not in VALID_INTERVALS:
        raise ValueError(f"Unsupported interval: {interval}. Valid intervals: {', '.join(VALID_INTERVALS)}")
    unit = interval[-1]
    value = int(interval[:-1])
    if unit == 'm':
        return value * 60
    elif unit == 'h':
        return value * 3600
    elif unit == 'd':
        return value * 86400
    elif unit == 'w':
        return value * 7 * 86400
    elif unit == 'M':
        return value * 30 * 86400
    else:
        raise ValueError(f"Unsupported interval unit: {unit}")