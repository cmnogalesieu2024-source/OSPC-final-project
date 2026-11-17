"""NumPy: all paths of a chunk as one array, loop over days.

With workers=1 the chunks run one after the other on one core; with more
workers they are spread over a process pool. Run with OMP_NUM_THREADS=1 so
NumPy does not start threads of its own inside each worker.
"""

import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np


def simulate_chunk_np(n_paths, ss, p):
    rng = np.random.default_rng(ss)
    x = np.zeros(n_paths)
    hit = np.zeros(n_paths, dtype=bool)
    for _ in range(p.n_days):
        x += p.mu + p.sigma * rng.standard_normal(n_paths)
        if not p.terminal:
            hit |= (x >= p.log_hi) | (x <= p.log_lo)
    if p.terminal:
        hit = (x >= p.log_hi) | (x <= p.log_lo)
    return int(hit.sum())


def _chunk(p, task):
    n, ss = task
    return simulate_chunk_np(n, ss, p)


def _noop(_):
    return None


def run(p, tasks, workers):
    if workers == 1:
        t0 = time.perf_counter()
        hits = sum(_chunk(p, t) for t in tasks)
        return hits, 0.0, time.perf_counter() - t0
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        list(pool.map(_noop, range(workers)))
        t1 = time.perf_counter()
        hits = sum(pool.map(partial(_chunk, p), tasks))
        t2 = time.perf_counter()
    return hits, t1 - t0, t2 - t1
