"""The auctioneer's shill (SPEC §2.3), forfeited deposits burned (ADR-0001).

Rule in plain English: before seeing any bid, the auctioneer commits one fake
bid s and posts the deposit C. After the real reveals arrive it either reveals
the shill or conceals it, whichever pays more:
  - s between the top two real bids (and >= reserve): reveal, winner pays s.
  - s below the second bid or the reserve: reveal, nothing changes.
  - s above the top real bid ("overshoot"): conceal and keep the honest price
    but forfeit C, or reveal and the shill wins, so no sale. It gets
    max(price - C, 0): a deposit larger than the price deters no further.
  - no real bid reaches the reserve: no sale either way, payoff 0.
Ties with the top real bid go to the real bidder (Ferreira & Weinberg Ex. 4.1).
Failed honest reveals forfeit deposits that are burned, so they never reach
the auctioneer.
"""

from typing import NamedTuple

import numpy as np

from dra_sim.auction import revenue, top_two
from dra_sim.cell import draw

S_GRID = np.round(np.arange(0, 1.0 + 1e-9, 0.005), 6)  # shill bids tried (SPEC §3)
CHUNK = 10_000  # auctions processed at once in shill_check (memory bound)
MC_Z = 3.0  # Monte Carlo check only: profitable iff above 3 s.e. (ADR-0003); Phase 1 uses exact.py


class ShillResult(NamedTuple):
    profit: np.ndarray   # mean shill profit for each s in S_GRID
    se: np.ndarray       # its standard error
    best_s: float
    max_profit: float
    deterred: bool


def shill_payoff(bids, revealed, s, C, r, failed=0, forfeit_to="burn"):
    """Auctioneer payoff per auction with a shill at s (scalar, or a column of
    shill values to get one row per s). It compares its two choices:

      reveal:  the shill counts as a bid. If it is above every real bid (and
               >= r) it "wins": no sale. Otherwise the winner pays the second-
               highest of the real bids and the shill (at least r).
      conceal: the honest outcome, but the shill's own deposit C is forfeited.

    `failed` = number of failed honest joiners (k) per auction, whose k * C in
    deposits goes where `forfeit_to` says (SPEC Phase 2):
      burn        nobody gets it (main design, ADR-0001).
      auctioneer  the auctioneer always gets it, its own concealed deposit too,
                  so concealing costs nothing.
      winner      the winner gets it; a revealed shill that wins collects k * C;
                  with no sale it is burned.
    """
    b1, b2 = top_two(bids, revealed)
    sale = b1 >= r
    price0 = np.where(sale, np.maximum(b2, r), 0.0)  # honest revenue
    pool = failed * C  # honest deposits forfeited in this auction
    shill_wins = (s > b1) & (s >= r)  # ties go to the real bidder (Ex. 4.1)
    reveal_price = np.where(sale & ~shill_wins, np.maximum(np.maximum(b2, s), r), 0.0)
    if forfeit_to == "auctioneer":
        reveal = reveal_price + pool
        conceal = price0 + pool  # its own deposit comes back to it
    elif forfeit_to == "winner":
        reveal = reveal_price + np.where(shill_wins, pool, 0.0)
        conceal = price0 - C
    else:  # burn
        reveal = reveal_price
        conceal = price0 - C
    return np.maximum(reveal, conceal)


def honest_payoff(bids, revealed, failed, C, r, forfeit_to):
    """Auctioneer payoff with no shill: the revenue, plus the failed joiners'
    forfeits when they are paid to the auctioneer."""
    return revenue(bids, revealed, r) + (failed * C if forfeit_to == "auctioneer" else 0.0)


def shill_check(n, p, C, config, cutoff=None):
    """Best shill at one cell, given who joins (values >= cutoff; default r).

    Profit at s = mean(payoff with shill at s - honest payoff), same auctions
    for every s. The cell is deterred when no s earns a profit that is
    statistically above zero (profit <= MC_Z = 3 standard errors):
    Monte Carlo noise alone must not count as a profitable shill. 3, not 2,
    because ~200 shill bids are tested per cell (ADR-0003).
    """
    cutoff = config.r if cutoff is None else cutoff
    values, fail_draws = draw(n, config)
    joined = values >= cutoff
    revealed = (fail_draws >= p) & joined
    failed = (joined & ~revealed).sum(axis=1)  # k: failed honest joiners
    # Sum gains in chunks of auctions so memory stays ~(201 x CHUNK) per call.
    total = np.zeros(len(S_GRID))
    total_sq = np.zeros(len(S_GRID))
    for start in range(0, len(values), CHUNK):
        v, rev, k = (a[start : start + CHUNK] for a in (values, revealed, failed))
        gain = (shill_payoff(v, rev, S_GRID[:, None], C, config.r, k, config.forfeit_to)
                - honest_payoff(v, rev, k, C, config.r, config.forfeit_to))
        total += gain.sum(axis=1)
        total_sq += (gain**2).sum(axis=1)
    T = len(values)
    profit = total / T
    se = np.sqrt(np.maximum(total_sq - T * profit**2, 0) / (T - 1) / T)
    best = int(np.argmax(profit))
    return ShillResult(profit, se, S_GRID[best], profit[best], bool(np.all(profit <= MC_Z * se)))
