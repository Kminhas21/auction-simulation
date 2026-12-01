"""Deadline tradeoff (SPEC §4.2).

Rule in plain English: a reveal arrives after a random delay ~ Exp(lam), so it
misses a deadline T with probability p(T) = exp(-lam * T). A longer deadline
cuts failures but keeps every deposit locked longer, costing rho * C per unit
time. Per-bidder expected cost:
    K(T) = p(T) * C + rho * C * T.
Setting dK/dT = -lam * C * exp(-lam * T) + rho * C = 0 gives
    T* = ln(lam / rho) / lam,   or T* = 0 when lam <= rho (waiting never pays).
The shill's deposit does not pay the lock-up cost (simplification, SPEC §4.2).
"""

import math

import numpy as np


def fail_rate(T, config):
    """p(T): chance an honest reveal misses deadline T."""
    return np.exp(-config.lam * np.asarray(T, dtype=float))


def bidder_cost(T, C, config):
    """K(T): expected forfeit plus the cost of locking the deposit for T."""
    return fail_rate(T, config) * C + config.rho * C * np.asarray(T, dtype=float)


def optimal_deadline(config):
    """T* = ln(lam / rho) / lam, the deadline that minimizes K(T)."""
    if config.lam <= config.rho:
        return 0.0
    return math.log(config.lam / config.rho) / config.lam
