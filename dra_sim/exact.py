"""Exact shill profit and revenue (#10): no sampling, so no seed and no noise.

Rule in plain English: describe one honest bidder by their *revealed* bid,
which is missing when they did not join (value below the cutoff c) or their
reveal failed (chance p). The chance that one bidder's revealed bid is at most
x (a missing bid counts as below everything) is
    G(x) = 1 - (1 - p) * (1 - max(x, c)).
Bidders are independent, so the top two revealed bids b1 >= b2 follow the
usual order statistics, e.g. P(b2 <= t, b1 >= s) = n G(t)^(n-1) (1 - G(s))
for t < s. With M = max(b2, r) the honest price, a shill at s > r under the
burn rule (shill.py):
  gain  A(s): b1 >= s, the price rises from M to max(M, s):
        A = n (1 - G(s)) * integral_r^s G(t)^(n-1) dt
  loss  B(s): r <= b1 < s, the shill overshoots and the seller loses min(C, M):
        B = min(C, r) (G(s)^n - G(r)^n)
            + integral_r^min(C, s) [G(s)^n + (n-1) G(u)^n - n G(s) G(u)^(n-1)] du
A shill at or below r never changes the price, so its profit is 0. G is
piecewise linear, so every integral of G^k has a closed form (_int_pow).
"""

import numpy as np
from scipy.optimize import minimize_scalar

from dra_sim.shill import S_GRID, ShillResult

TOL = 1e-12  # floating-point slack: a shill earning less than this earns nothing


def _G(x, p, c):
    return 1 - (1 - p) * (1 - np.maximum(x, c))


def _int_pow(k, lo, hi, p, c):
    """Integral of G(t)^k from lo to hi (elementwise; 0 where hi <= lo)."""
    lo, hi = np.broadcast_arrays(np.asarray(lo, float), np.asarray(hi, float))
    # flat piece [lo, c): G is constant there
    flat = np.clip(np.minimum(hi, c) - lo, 0, None) * _G(0.0, p, c) ** k
    # linear piece [max(lo, c), hi]: G(t) = p + (1 - p) t
    a = np.maximum(lo, c)
    b = 1 - p
    if b == 0:  # every reveal fails: G = 1
        rise = np.clip(hi - a, 0, None)
    else:
        rise = np.where(hi > a, (_G(hi, p, c) ** (k + 1) - _G(a, p, c) ** (k + 1)) / (b * (k + 1)), 0.0)
    return flat + rise


def exact_profit(s, n, p, C, cutoff, r):
    """Expected shill profit at bid s (scalar or array), burned forfeits."""
    s = np.asarray(s, float)
    Gs, Gr = _G(s, p, cutoff), _G(r, p, cutoff)
    gain = n * (1 - Gs) * _int_pow(n - 1, r, s, p, cutoff)
    loss = min(C, r) * (Gs**n - Gr**n)
    if C > r:  # overshoots where the honest price M = b2 is above r but below C
        top = np.minimum(C, s)
        loss = loss + (Gs**n * np.clip(top - r, 0, None) + (n - 1) * _int_pow(n, r, top, p, cutoff)
                       - n * Gs * _int_pow(n - 1, r, top, p, cutoff))
    profit = np.where(s > r, gain - loss, 0.0)
    return float(profit) if profit.ndim == 0 else profit


def exact_revenue(n, p, cutoff, r):
    """Expected revenue E[max(b2, r) 1{b1 >= r}] = r P(b1 >= r) + E[(b2 - r)^+]."""
    Gr = _G(r, p, cutoff)
    tail = (1 - r) - n * _int_pow(n - 1, r, 1.0, p, cutoff) + (n - 1) * _int_pow(n, r, 1.0, p, cutoff)
    return float(r * (1 - Gr**n) + tail)


def exact_shill_check(n, p, C, config, cutoff):
    """The cell's shill check with exact profits, same shape as shill.shill_check
    (se is 0: nothing is sampled). Deterred iff no shill bid earns more than
    rounding error. The 0.005 grid is refined around its best point, so a narrow
    profitable spike between two grid bids is not missed."""
    if config.forfeit_to != "burn":
        raise ValueError("exact deterrence covers burned forfeits only; Phase 2 uses Monte Carlo")
    profit = exact_profit(S_GRID, n, p, C, cutoff, config.r)
    best = int(np.argmax(profit))
    best_s, max_profit = float(S_GRID[best]), float(profit[best])
    # refine around the best bid ABOVE the reserve (bids at or below r earn exactly 0,
    # so when nothing on the grid pays, argmax would otherwise point at s = 0)
    above = np.flatnonzero(S_GRID > config.r)
    centre = float(S_GRID[above[np.argmax(profit[above])]])
    lo, hi = max(config.r, centre - 0.005), min(S_GRID[-1], centre + 0.005)
    refined = minimize_scalar(lambda x: -exact_profit(x, n, p, C, cutoff, config.r), bounds=(lo, hi),
                              method="bounded", options={"xatol": 1e-9})
    if -refined.fun > max_profit:
        best_s, max_profit = float(refined.x), float(-refined.fun)
    return ShillResult(profit, np.zeros_like(profit), best_s, max_profit, max_profit <= TOL)
