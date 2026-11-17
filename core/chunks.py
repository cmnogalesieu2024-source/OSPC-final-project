"""Split the paths into chunks, each with its own reproducible random stream.

Streams are made per chunk, not per worker: whichever worker runs a chunk,
the chunk draws the same numbers, so the total does not depend on the
number of workers or on the order in which they finish.
"""

import numpy as np


def chunk_sizes(n_paths: int, n_chunks: int) -> list[int]:
    """Split n_paths into n_chunks sizes that differ by at most one."""
    n_chunks = min(n_chunks, n_paths)
    base, extra = divmod(n_paths, n_chunks)
    return [base + 1 if i < extra else base for i in range(n_chunks)]


def chunk_streams(root_seed: int, n_chunks: int) -> list[np.random.SeedSequence]:
    """One independent SeedSequence per chunk."""
    return np.random.SeedSequence(root_seed).spawn(n_chunks)


def python_seed(ss: np.random.SeedSequence) -> int:
    """Turn a SeedSequence into an integer seed for random.Random."""
    a, b = ss.generate_state(2, dtype=np.uint64)
    return (int(a) << 64) | int(b)


def make_tasks(n_paths: int, n_chunks: int, root_seed: int):
    """List of (chunk_size, SeedSequence) pairs, in chunk order."""
    sizes = chunk_sizes(n_paths, n_chunks)
    return list(zip(sizes, chunk_streams(root_seed, len(sizes))))
