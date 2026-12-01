"""Censorship by the auctioneer (SPEC Phase 2).

Rule in plain English: honest reveals sit in a public mempool, so the
auctioneer sees each one before it lands and can block (censor) any of them.
A censored reveal looks exactly like a reveal failure: the bid does not count
and the deposit is forfeited, to wherever `forfeit_to` sends forfeits. After
seeing the reveals the auctioneer picks the subset to censor, and whether to
reveal its shill, that pays it most. We try every subset (2^n, fine for n <= 5).
"""

from pathlib import Path

import numpy as np

from dra_sim.cell import draw
from dra_sim.shill import CHUNK, S_GRID, honest_payoff, shill_payoff
from dra_sim.sweeps import _write

NO_SHILL = -1.0  # a "shill" below every bid and the reserve changes nothing


def best_censored_payoff(bids, revealed, failed, s, C, r, forfeit_to):
    """Auctioneer's best payoff per auction over every subset of honest reveals
    it could censor (including none), with a shill at s (or NO_SHILL)."""
    n = bids.shape[1]
    best = None
    for mask in range(2**n):
        blocked = np.array([(mask >> j) & 1 for j in range(n)], dtype=bool)
        censored = revealed & blocked  # only a reveal that arrived can be blocked
        payoff = shill_payoff(bids, revealed & ~censored, s, C, r,
                              failed=failed + censored.sum(axis=1), forfeit_to=forfeit_to)
        best = payoff if best is None else np.maximum(best, payoff)
    return best


STRATEGIES = ("honest", "shill", "censor", "shill+censor")
REGIMES = ("burn", "auctioneer", "winner")


def _mean_se(total, total_sq, T):
    mean = total / T
    return mean, np.sqrt(np.maximum(total_sq - T * mean**2, 0) / (T - 1) / T)


def strategy_payoffs(n, p, C, config, forfeit_to):
    """Mean auctioneer payoff (and s.e.) of each strategy, on the same auctions,
    with everyone joining so every regime faces the same bidders (F5):
      honest        run the auction straight.
      shill         best blind shill bid s, no censorship.
      censor        no shill; censor the best subset of reveals.
      shill+censor  best blind shill s, then censor the best subset.
    Each comes with its paired gain over honest (same auctions) and that gain's
    s.e., which is what separates a real gain from noise. The best s is chosen
    on the same draws, so a shill gain is biased up by about one s.e.
    """
    values, fail_draws = draw(n, config)  # same auctions for every regime
    revealed = fail_draws >= p
    failed = (~revealed).sum(axis=1)
    r, S = config.r, S_GRID[:, None]
    sums = {k: 0.0 for k in STRATEGIES}
    sqs = {k: 0.0 for k in STRATEGIES}
    gain_sqs = {k: 0.0 for k in STRATEGIES}
    for start in range(0, len(values), CHUNK):
        v, rev, k = (a[start : start + CHUNK] for a in (values, revealed, failed))
        payoffs = {
            "honest": honest_payoff(v, rev, k, C, r, forfeit_to),
            "shill": shill_payoff(v, rev, S, C, r, k, forfeit_to),
            "censor": best_censored_payoff(v, rev, k, NO_SHILL, C, r, forfeit_to),
            "shill+censor": best_censored_payoff(v, rev, k, S, C, r, forfeit_to),
        }
        for name, x in payoffs.items():
            sums[name] = sums[name] + x.sum(axis=-1)
            sqs[name] = sqs[name] + (x**2).sum(axis=-1)
            gain_sqs[name] = gain_sqs[name] + ((x - payoffs["honest"]) ** 2).sum(axis=-1)
    T = len(values)
    out = {}
    for name in STRATEGIES:
        mean, se = _mean_se(sums[name], sqs[name], T)
        best = int(np.argmax(mean)) if np.ndim(mean) else ()  # best blind shill bid
        gain = mean[best] - sums["honest"] / T
        _, gain_se = _mean_se(gain * T, gain_sqs[name][best], T)
        out[name] = (float(mean[best]), float(se[best]), float(gain), float(gain_se))
    return out


def forfeit_sweep(config, n=3, p=0.1, C_values=None, out_dir="results"):
    """F5 data: payoff of each strategy under each forfeit regime, per deposit."""
    C_values = tuple(np.round(np.arange(0, 1.0001, 0.1), 2)) if C_values is None else C_values
    rows = []
    for regime in REGIMES:
        for C in C_values:
            for name, (payoff, se, gain, gain_se) in strategy_payoffs(n, p, C, config, regime).items():
                rows.append({"regime": regime, "C": float(C), "strategy": name, "payoff": payoff,
                             "se": se, "gain": gain, "gain_se": gain_se})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    _write(Path(out_dir) / "f5_payoffs.csv", rows)
    return rows
