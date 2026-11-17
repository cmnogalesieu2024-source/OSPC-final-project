"""Process pool over chunks: real parallelism on standard Python."""

import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from core.chunks import python_seed
from core.model import simulate_chunk


def _chunk(p, task):
    n, ss = task
    return simulate_chunk(n, python_seed(ss), p)


def _noop(_):
    return None


def run(p, tasks, workers):
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        # force every worker process to start, so start-up is timed apart
        list(pool.map(_noop, range(workers)))
        t1 = time.perf_counter()
        hits = sum(pool.map(partial(_chunk, p), tasks))
        t2 = time.perf_counter()
    return hits, t1 - t0, t2 - t1
