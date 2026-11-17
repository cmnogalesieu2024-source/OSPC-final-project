"""Sequential baseline: every chunk, one after the other, in pure Python."""

import time

from core.chunks import python_seed
from core.model import simulate_chunk


def run(p, tasks, workers=1):
    t0 = time.perf_counter()
    hits = sum(simulate_chunk(n, python_seed(ss), p) for n, ss in tasks)
    return hits, 0.0, time.perf_counter() - t0
