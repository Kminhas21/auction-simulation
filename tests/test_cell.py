import pytest

from dra_sim.cell import simulate_revenue
from dra_sim.config import Config

BIG = Config(trials=100_000)


# SPEC §7 check 1: 2n(1 - r^(n+1))/(n+1) - (1 - r^n) with r = 0.5, worked by hand
@pytest.mark.parametrize("n, expected", [(2, 5 / 12), (3, 0.53125), (5, 0.671875)])
def test_revenue_at_zero_failure_matches_closed_form(n, expected):
    mean, se = simulate_revenue(n=n, p=0.0, config=BIG)
    assert abs(mean - expected) < 0.005


def test_revenue_with_reveal_failures_matches_hand_worked_value():
    # n = 2, p = 0.1: both reveal w.p. 0.81 (revenue 5/12), exactly one reveals
    # w.p. 0.18 (lone bidder pays r when v >= r: 0.5 * 0.5 = 0.25), none w.p. 0.01.
    mean, se = simulate_revenue(n=2, p=0.1, config=BIG)
    assert abs(mean - (0.81 * 5 / 12 + 0.18 * 0.25)) < 0.005


def test_same_seed_gives_identical_result():
    assert simulate_revenue(3, 0.2, Config()) == simulate_revenue(3, 0.2, Config())
    assert simulate_revenue(3, 0.2, Config()) != simulate_revenue(3, 0.2, Config(seed=7))


def test_common_random_numbers_make_revenue_fall_with_failure_rate():
    # Same bidders in every cell, so a higher p can only remove bids. Steps are
    # far smaller than the standard error, so independent draws would shuffle them.
    revs = [simulate_revenue(3, p, Config())[0] for p in (0.100, 0.101, 0.102, 0.103)]
    assert revs == sorted(revs, reverse=True)
