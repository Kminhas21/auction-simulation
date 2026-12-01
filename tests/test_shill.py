import numpy as np
import pytest

from dra_sim.config import Config
from dra_sim.participation import solve_cutoff
from dra_sim.shill import S_GRID, shill_check, shill_payoff

BIG = Config(trials=100_000)


def deterrence_threshold(n, p, config):
    """Smallest grid deposit at which the cell is deterred."""
    return next(C for C in config.C_grid if shill_check(n, p, C, config).deterred)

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


@pytest.mark.parametrize("s", [1.0, 1.5, 2.0])
def test_ferreira_weinberg_example_4_1_no_shill_pays(s):
    # One bidder, value 1 or 2 with equal chance, reserve 1, deposit 1.
    bids = np.array([[1.0], [2.0]])
    revealed = np.array([[True], [True]])
    honest = 1.0  # bidder always pays the reserve
    assert shill_payoff(bids, revealed, s, 1.0, r=1.0).mean() - honest <= 0


def test_example_4_1_shill_at_2_gains_one_and_loses_one():
    payoffs = shill_payoff(np.array([[1.0], [2.0]]), np.array([[True], [True]]), 2.0, 1.0, r=1.0)
    assert (payoffs - 1.0).tolist() == [-1.0, 1.0]


def test_shill_below_reserve_changes_nothing():
    assert shill_payoff(BIDS, BOTH, 0.4, 0.3, r=0.5).tolist() == [0.7]


def test_bidders_below_cutoff_do_not_join():
    # With cutoff 1.0 nobody joins, so there is never a sale and no shill can profit.
    result = shill_check(n=2, p=0.0, C=0.0, config=Config(), cutoff=1.0)
    assert result.max_profit == 0 and result.deterred


def test_zero_deposit_lets_a_shill_profit():
    result = shill_check(n=2, p=0.0, C=0.0, config=Config())
    assert not result.deterred and result.max_profit > 0


def test_single_bidder_threshold_is_the_reserve():
    # SPEC §7 check 2: profit = (s - 0.5)(1 - s - min(C, 0.5)) => C* = 0.5 exactly
    # two grid steps (+ float slack): the 3-s.e. rule measures 0.46 at 100k trials,
    # a known downward bias (ADR-0003)
    assert deterrence_threshold(1, 0.0, BIG) == pytest.approx(0.5, abs=0.04 + 1e-9)


@pytest.mark.parametrize("n", [2, 3, 5])
def test_theorem_4_1_reserve_sized_deposit_deters(n):
    # Ferreira & Weinberg Thm 4.1: deposit = reserve deters for MHR values at p = 0
    assert deterrence_threshold(n, 0.0, BIG) <= 0.5 + 0.02


# Free-reserve shill (ADR-0002): under interim participation nobody bids in
# [r, v_hat), so a shill at v_hat never overshoots. It gains s - r exactly when
# one joiner reveals: profit = (s - r) * P(exactly one revealed joiner).
@pytest.mark.parametrize("n, p, C", [(2, 0.1, 1.0), (3, 0.2, 0.5)])
def test_free_reserve_shill_profit_matches_closed_form(n, p, C):
    config = Config(trials=20_000)
    cutoff = solve_cutoff(n, p, C, config)
    result = shill_check(n, p, C, config, cutoff=cutoff)
    i = np.searchsorted(S_GRID, cutoff, side="right") - 1  # last grid shill <= cutoff
    q = (1 - cutoff) * (1 - p)  # chance one bidder joins and reveals
    expected = (S_GRID[i] - config.r) * n * q * (1 - q) ** (n - 1)
    assert result.profit[i] == pytest.approx(expected, abs=3 * result.se[i])
    assert not result.deterred


def test_a_shill_tied_with_the_reserve_is_not_a_false_alarm():
    # Seed 2026, n = 3, everyone joins: a shill at s = 0.505 earns ~0 in theory
    # (r = 0.5 is the revenue-best reserve) but measured 2.01 s.e. by luck.
    # With ~200 shill bids tested per cell, the bar is 3 s.e. (ADR-0003).
    result = shill_check(3, 0.05, 0.6, Config(trials=100_000), cutoff=0.0)
    assert result.deterred
