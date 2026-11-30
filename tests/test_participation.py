import numpy as np
import pytest

from dra_sim.config import Config
from dra_sim.participation import expected_surplus, solve_cutoff


def test_surplus_without_failures_matches_hand_integral():
    # n = 2, p = 0, everyone above r joins: u(v) = ∫_0.5^v x dx = (v² - 0.25) / 2
    assert expected_surplus(0.9, n=2, p=0.0, cutoff=0.5, r=0.5) == pytest.approx(0.28)


def monte_carlo_surplus(v, n, p, cutoff, r, trials=400_000, seed=1):
    """Independent estimate: simulate the n - 1 rivals directly."""
    rng = np.random.default_rng(seed)
    rivals = rng.random((trials, n - 1))
    shows = (rivals >= cutoff) & (rng.random((trials, n - 1)) >= p)
    best_rival = np.where(shows, rivals, -np.inf).max(axis=1)
    wins = (v >= r) & (v > best_rival)
    gain = np.where(wins, v - np.maximum(best_rival, r), 0.0)
    return gain.mean(), gain.std(ddof=1) / np.sqrt(trials)


@pytest.mark.parametrize(
    "v, n, p, cutoff", [(0.8, 3, 0.2, 0.6), (0.95, 5, 0.1, 0.55), (0.7, 2, 0.4, 0.5)]
)
def test_closed_form_surplus_matches_monte_carlo(v, n, p, cutoff):
    mc, se = monte_carlo_surplus(v, n, p, cutoff, r=0.5)
    assert abs(expected_surplus(v, n, p, cutoff, r=0.5) - mc) < 2 * se + 1e-9


@pytest.mark.parametrize("C", [0.0, 0.3, 1.0])
def test_no_failures_means_everyone_above_reserve_joins(C):
    # SPEC §7 check 3: at p = 0 no deposit is ever lost
    assert solve_cutoff(n=3, p=0.0, C=C, config=Config()) == 0.5


def test_nobody_joins_when_forfeit_outweighs_any_gain():
    # p = 0.5, C = 1: expected forfeit 0.5 exceeds (1 - p) * u(1) <= 0.25
    assert solve_cutoff(n=2, p=0.5, C=1.0, config=Config()) == 1.0


@pytest.mark.parametrize(
    "n, p, C",
    [(2, 0.2, 0.3), (5, 0.04, 0.86)],  # second cell made naive iteration oscillate
)
def test_interior_cutoff_balances_gain_against_forfeit(n, p, C):
    v_hat = solve_cutoff(n=n, p=p, C=C, config=Config())
    assert 0.5 < v_hat < 1
    gain = (1 - p) * expected_surplus(v_hat, n=n, p=p, cutoff=v_hat, r=0.5)
    assert gain == pytest.approx(p * C, abs=1e-3)
