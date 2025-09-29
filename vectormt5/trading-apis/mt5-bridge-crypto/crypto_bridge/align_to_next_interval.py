from datetime import datetime
import pytz
from get_interval_seconds import get_interval_seconds

def align_to_next_interval(interval):
    now = datetime.now(pytz.UTC)
    interval_seconds = get_interval_seconds(interval)
    elapsed = now.timestamp() % interval_seconds
    return interval_seconds - elapsed if elapsed != 0 else 0