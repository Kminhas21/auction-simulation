"""Simulate one grid cell: many honest auctions where reveals can fail.

Rule in plain English: each of n bidders has a value drawn from U[0, 1] and
bids it. Each reveal fails independently with probability p (the deposit is
forfeited, i.e. burned, and the bid does not count). Revenue follows the auction rule.

Common random numbers: values and a "failure draw" U per bidder come from the
same seed for every cell, and a reveal fails iff U < p. So two cells that
differ only in p see the same bidders, which keeps curves across p smooth.
"""

import numpy as np

from dra_sim.auction import revenue


def draw(n, config):
    """Values and failure draws, identical for every cell with the same n."""
    rng = np.random.default_rng(config.seed)
    values = rng.random((config.trials, n))
    fail_draws = rng.random((config.trials, n))
    return values, fail_draws


def simulate_revenue(n, p, config, cutoff=0.0):
    """Mean revenue and its standard error at failure rate p, when only
    bidders with value >= cutoff join (default: everyone)."""
    values, fail_draws = draw(n, config)
    rev = revenue(values, (fail_draws >= p) & (values >= cutoff), config.r)
    return rev.mean(), rev.std(ddof=1) / np.sqrt(len(rev))
