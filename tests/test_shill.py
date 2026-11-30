import numpy as np
import pytest

from dra_sim.shill import shill_payoff

BIDS = np.array([[0.9, 0.7]])
BOTH = np.array([[True, True]])


@pytest.mark.parametrize(
    "s, C, expected",
    [
        (0.8, 0.3, 0.8),    # sweet spot: winner pays the shill instead of 0.7
        (0.6, 0.3, 0.7),    # below second bid: reveal, no effect
        (0.95, 0.3, 0.4),   # overshoot: conceal, keep 0.7, forfeit 0.3
        (0.95, 0.9, 0.0),   # overshoot, deposit above price: reveal, no sale
        (0.9, 0.3, 0.9),    # tie with top bid goes to the real bidder
    ],
)
def test_auctioneer_payoff_follows_spec_table(s, C, expected):
    assert shill_payoff(BIDS, BOTH, s, C, r=0.5).tolist() == pytest.approx([expected])


def test_no_real_bid_above_reserve_pays_nothing():
    assert shill_payoff(np.array([[0.4, 0.3]]), BOTH, 0.8, 0.3, r=0.5).tolist() == [0.0]


def test_burn_rule_failed_honest_deposits_never_reach_auctioneer():
    # Both honest reveals fail; a revealed shill would "win" but collects nothing.
    none = np.array([[False, False]])
    assert shill_payoff(BIDS, none, 0.8, 0.3, r=0.5).tolist() == [0.0]


def test_ferreira_weinberg_example_4_1_shill_does_not_pay():
    # One bidder, value 1 or 2 with equal chance, reserve 1, deposit 1, shill at 2.
    bids = np.array([[1.0], [2.0]])
    revealed = np.array([[True], [True]])
    honest = 1.0  # bidder always pays the reserve
    assert shill_payoff(bids, revealed, 2.0, 1.0, r=1.0).mean() - honest <= 0
