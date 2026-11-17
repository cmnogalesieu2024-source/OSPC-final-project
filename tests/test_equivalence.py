"""Every version must agree with the sequential baseline.

Run from the repository root:  python -m pytest -q tests/
"""

import math

import pytest

from core.chunks import make_tasks
from core.model import Params, terminal_probability
from versions import numpy_vec, processes, sequential, threads

P = Params(mu=0.0008, sigma=0.019)
PATHS, CHUNKS, SEED = 4_000, 40, 7


def se(prob, n):
    return math.sqrt(prob * (1.0 - prob) / n)


@pytest.fixture(scope="module")
def baseline():
    hits, _, _ = sequential.run(P, make_tasks(PATHS, CHUNKS, SEED))
    return hits


@pytest.mark.parametrize("workers", [1, 2, 3, 8])
def test_threads_exact(baseline, workers):
    hits, _, _ = threads.run(P, make_tasks(PATHS, CHUNKS, SEED), workers)
    assert hits == baseline


@pytest.mark.parametrize("workers", [1, 2, 4])
def test_processes_exact(baseline, workers):
    hits, _, _ = processes.run(P, make_tasks(PATHS, CHUNKS, SEED), workers)
    assert hits == baseline


def test_numpy_within_noise(baseline):
    # NumPy uses another random generator, so only sampling noise may differ
    n = 40_000
    hits, _, _ = numpy_vec.run(P, make_tasks(n, CHUNKS, SEED), 1)
    p_base = baseline / PATHS
    tol = 4 * math.hypot(se(p_base, PATHS), se(p_base, n))
    assert abs(hits / n - p_base) < tol


@pytest.mark.parametrize("version", [sequential, numpy_vec])
def test_known_answer_terminal(version):
    p = Params(mu=P.mu, sigma=P.sigma, terminal=True)
    n = 20_000 if version is sequential else 200_000
    hits, _, _ = version.run(p, make_tasks(n, CHUNKS, SEED), 1)
    exact = terminal_probability(p)
    assert abs(hits / n - exact) < 4 * se(exact, n)


def test_zero_volatility_by_hand():
    # drift alone: +0.15% a day crosses +30% (log 1.3 = 0.262) on day 175
    up = Params(mu=0.0015, sigma=0.0)
    flat = Params(mu=0.0, sigma=0.0)
    tasks = make_tasks(100, 10, SEED)
    assert sequential.run(up, tasks)[0] == 100
    assert sequential.run(flat, tasks)[0] == 0


def test_result_independent_of_chunk_order(baseline):
    tasks = make_tasks(PATHS, CHUNKS, SEED)
    hits, _, _ = sequential.run(P, list(reversed(tasks)))
    assert hits == baseline
