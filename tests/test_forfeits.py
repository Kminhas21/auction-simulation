"""Phase 2: where forfeited deposits go (SPEC Phase 2, ADR-0001).

Hand cases: two revealed bids 0.9 and 0.7, k failed honest joiners whose
deposits were forfeited, reserve 0.5.
"""

import numpy as np
import pytest

from dra_sim.shill import shill_payoff

BIDS = np.array([[0.9, 0.7]])
BOTH = np.array([[True, True]])
LOW = np.array([[0.4, 0.3]])  # no real bid reaches the reserve


@pytest.mark.parametrize(
    "forfeit_to, s, C, k, expected",
    [
        # burn: forfeits vanish, the Phase 1 table is unchanged
        ("burn", 0.95, 0.3, 2, 0.4),        # overshoot: conceal, 0.7 - 0.3
        ("burn", 0.8, 0.3, 2, 0.8),         # sweet spot
        # auctioneer: every forfeit (its own shill's too) comes back to it
        ("auctioneer", 0.95, 0.3, 2, 1.3),  # conceal for free: 0.7 + 2 * 0.3
        ("auctioneer", 0.95, 0.9, 0, 0.7),  # even a huge deposit costs nothing
        ("auctioneer", 0.8, 0.3, 1, 1.1),   # sweet spot 0.8 + 0.3
        # winner: the shill identity wins by revealing and collects k * C
        ("winner", 0.95, 0.3, 2, 0.6),      # max(0.7 - 0.3, 2 * 0.3)
        ("winner", 0.95, 0.3, 0, 0.4),      # nothing to collect: as burn
        ("winner", 0.8, 0.3, 2, 0.8),       # sweet spot: the real winner collects
    ],
)
def test_auctioneer_payoff_by_forfeit_regime(forfeit_to, s, C, k, expected):
    got = shill_payoff(BIDS, BOTH, s, C, r=0.5, failed=np.array([k]), forfeit_to=forfeit_to)
    assert got.tolist() == pytest.approx([expected])


@pytest.mark.parametrize("forfeit_to, s, expected", [
    ("burn", 0.8, 0.0),
    ("winner", 0.8, 0.9),        # shill >= r wins the no-sale auction, collects 3 * 0.3
    ("winner", 0.4, 0.0),        # shill below the reserve cannot win: forfeits burned
    ("auctioneer", 0.8, 0.9),    # forfeits arrive anyway
])
def test_no_real_bid_above_reserve_by_regime(forfeit_to, s, expected):
    got = shill_payoff(LOW, BOTH, s, 0.3, r=0.5, failed=np.array([3]), forfeit_to=forfeit_to)
    assert got.tolist() == pytest.approx([expected])
