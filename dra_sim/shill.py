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

import numpy as np

from dra_sim.auction import top_two


def shill_payoff(bids, revealed, s, C, r):
    """Auctioneer payoff per auction with a shill at s (scalar, or a column of
    shill values to get one row per s)."""
    b1, b2 = top_two(bids, revealed)
    sale = b1 >= r
    price0 = np.where(sale, np.maximum(b2, r), 0.0)  # honest revenue
    sweet = sale & (s >= np.maximum(b2, r)) & (s <= b1)
    overshoot = sale & (s > b1)
    return np.where(sweet, s, np.where(overshoot, np.maximum(price0 - C, 0.0), price0))
