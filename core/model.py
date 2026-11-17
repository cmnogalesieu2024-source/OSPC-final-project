"""Price model and hit test shared by every version.

The price follows geometric Brownian motion. We simulate the log of the
price relative to the starting price, so each trading day adds one normal
draw with the historical mean and standard deviation of daily log returns.
A path is a "hit" if it rises more than `up` or falls more than `down`
at any point during the year (or only at year end, when terminal=True).
"""

import math
import random
from dataclasses import dataclass, asdict
import json


@dataclass(frozen=True)
class Params:
    mu: float           # mean daily log return
    sigma: float        # standard deviation of daily log returns
    up: float = 0.20    # upper threshold: +20%
    down: float = 0.10  # lower threshold: -10%
    n_days: int = 252   # trading days in one year
    terminal: bool = False  # True: check only the end-of-year price

    @property
    def log_hi(self) -> float:
        return math.log(1.0 + self.up)

    @property
    def log_lo(self) -> float:
        return math.log(1.0 - self.down)

    def to_json(self, path):
        with open(path, "w") as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def from_json(cls, path):
        with open(path) as f:
            return cls(**json.load(f))


def simulate_chunk(n_paths: int, seed: int, p: Params) -> int:
    """Simulate n_paths paths in pure Python and return how many hit.

    This is the hot loop: a loop over days inside a loop over paths.
    Each chunk owns its own random.Random, so threads never share state.
    """
    gauss = random.Random(seed).gauss
    mu, sigma = p.mu, p.sigma
    hi, lo = p.log_hi, p.log_lo
    n_days = p.n_days
    hits = 0

    if p.terminal:
        for _ in range(n_paths):
            x = 0.0
            for _ in range(n_days):
                x += mu + sigma * gauss(0.0, 1.0)
            if x >= hi or x <= lo:
                hits += 1
        return hits

    for _ in range(n_paths):
        x = 0.0
        for _ in range(n_days):
            x += mu + sigma * gauss(0.0, 1.0)
            if x >= hi or x <= lo:
                hits += 1
                break
    return hits


def terminal_probability(p: Params) -> float:
    """Exact probability for the end-of-year check (known-answer test).

    The sum of n_days normal daily log returns is normal, so the
    probability of ending above +up or below -down is read off the
    normal distribution.
    """
    mean = p.mu * p.n_days
    std = p.sigma * math.sqrt(p.n_days)
    cdf = lambda z: 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    return cdf((p.log_lo - mean) / std) + 1.0 - cdf((p.log_hi - mean) / std)
