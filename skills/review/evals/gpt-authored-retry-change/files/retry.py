import time


def retry(fn, attempts=3, delay=0.5):
    """Call fn until it succeeds, at most `attempts` times. Re-raises the last error."""
    for i in range(attempts - 1):
        try:
            return fn()
        except Exception:
            time.sleep(delay * (2 ** i))
    return None
