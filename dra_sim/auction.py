"""The auction rule (SPEC §2.2 step 5), for a batch of auctions at once.

Rule in plain English: only revealed bids count. If the highest revealed bid
is at least the reserve r, that bidder wins and pays the larger of the
second-highest revealed bid and r. Otherwise there is no sale and revenue is 0.
Forfeited deposits are burned, so they never appear in revenue.
"""

import numpy as np


def top_two(bids, revealed):
    """Highest and second-highest revealed bid per auction (-inf if missing).

    bids, revealed: arrays of shape (auctions, bidders); revealed is boolean.
    """
    counted = np.where(revealed, bids, -np.inf)  # a non-reveal counts as no bid
    top2 = -np.sort(-counted, axis=1)[:, :2]
    b2 = top2[:, 1] if counted.shape[1] > 1 else np.full(len(counted), -np.inf)
    return top2[:, 0], b2


def revenue(bids, revealed, r):
    """Seller revenue per auction."""
    b1, b2 = top_two(bids, revealed)
    return np.where(b1 >= r, np.maximum(b2, r), 0.0)
