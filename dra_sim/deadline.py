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
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np

from dra_sim.sweeps import _write, run_cell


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


def _run(cell, config):
    n, T, C = cell
    row = run_cell(n, float(fail_rate(T, config)), C, replace(config, lockup_T=T))
    row.pop("runtime_s")  # timing is logged by the main sweep only
    return {"T": T, **row}


def deadline_sweep(config, n_values=None, out_dir="results", workers=None):
    """Re-run every (n, C) cell at each deadline T in config.T_grid, with
    p = p(T) and the lock-up cost in the join rule. Writes deadline.csv (one
    row per (T, n, C)) and deadline_cost.csv (K(T) / C on a fine T grid, for F3).
    """
    n_values = config.n_values if n_values is None else n_values
    cells = [(n, T, C) for n in n_values for T in config.T_grid for C in config.C_grid]
    workers = workers or max(1, (os.cpu_count() or 2) - 8)
    if workers == 1:
        rows = [_run(cell, config) for cell in cells]
    else:
        with ProcessPoolExecutor(workers) as pool:
            rows = list(pool.map(partial(_run, config=config), cells, chunksize=8))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _write(out / "deadline.csv", rows)
    T_fine = np.round(np.arange(0, max(config.T_grid) + 1e-9, 0.01), 4)
    _write(out / "deadline_cost.csv", [
        {"T": float(T), "p": float(fail_rate(T, config)), "K_per_C": float(bidder_cost(T, 1.0, config))}
        for T in T_fine
    ])
    return rows


def window_width(rows, C_step):
    """Safe-window width per (n, T): how much of the deposit grid is both
    deterred (with someone still joining) and participation_ok."""
    width = {}
    for r in rows:
        key = (int(r["n"]), r["T"])
        safe = r["deterred"] and r["participation_ok"] and r["mean_joiners"] > 0
        width[key] = width.get(key, 0.0) + (C_step if safe else 0.0)
    return width
