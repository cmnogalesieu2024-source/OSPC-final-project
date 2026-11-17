"""Threads over chunks. Same file for standard Python (GIL) and 3.14t (no GIL)."""

import time
from concurrent.futures import ThreadPoolExecutor

from core.chunks import python_seed
from core.model import simulate_chunk


def _chunk(p, task):
    n, ss = task
    return simulate_chunk(n, python_seed(ss), p)


def run(p, tasks, workers):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(lambda _: None, range(workers)))  # start the threads
        t1 = time.perf_counter()
        # map returns results in chunk order, so the sum never depends on
        # which thread finished first
        hits = sum(pool.map(lambda t: _chunk(p, t), tasks))
        t2 = time.perf_counter()
    return hits, t1 - t0, t2 - t1
