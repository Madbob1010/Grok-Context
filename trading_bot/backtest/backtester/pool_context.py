from contextlib import contextmanager
from multiprocessing import Pool

@contextmanager
def pool_context(*args, **kwargs):
    """Context manager for multiprocessing Pool with proper cleanup."""
    pool = Pool(*args, **kwargs)
    try:
        yield pool
    finally:
        pool.close()
        pool.join()
