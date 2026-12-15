# shop-client

`retry(fn, attempts=3, delay=0.5)` calls `fn` up to `attempts` times, waiting
`delay`, then twice as long, between tries. When every try fails it re-raises
the last error, so callers never get a silent `None`.
