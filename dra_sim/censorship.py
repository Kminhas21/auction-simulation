"""Censorship by the auctioneer (SPEC Phase 2).

Rule in plain English: honest reveals sit in a public mempool, so the
auctioneer sees each one before it lands and can block (censor) any of them.
A censored reveal looks exactly like a reveal failure: the bid does not count
and the deposit is forfeited, to wherever `forfeit_to` sends forfeits. After
seeing the reveals the auctioneer picks the subset to censor, and whether to
reveal its shill, that pays it most. We try every subset (2^n, fine for n <= 5).
"""

import numpy as np

from dra_sim.shill import shill_payoff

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
