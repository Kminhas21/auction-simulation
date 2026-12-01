import numpy as np
import pytest

from dra_sim.config import Config
from dra_sim.participation import expected_surplus, forfeit_bonus, participation, solve_cutoff


def test_surplus_without_failures_matches_hand_integral():
    # n = 2, p = 0, everyone above r joins: u(v) = ∫_0.5^v x dx = (v² - 0.25) / 2
    assert expected_surplus(0.9, n=2, p=0.0, cutoff=0.5, r=0.5) == pytest.approx(0.28)


def monte_carlo_surplus(v, n, p, cutoff, r, trials=400_000, seed=1):
    """Independent estimate: simulate the n - 1 rivals directly."""
    rng = np.random.default_rng(seed)
    rivals = rng.random((trials, n - 1))
    shows = (rivals >= cutoff) & (rng.random((trials, n - 1)) >= p)
    best_rival = np.where(shows, rivals, -np.inf).max(axis=1, initial=-np.inf)
    wins = (v >= r) & (v > best_rival)
    gain = np.where(wins, v - np.maximum(best_rival, r), 0.0)
    return gain.mean(), gain.std(ddof=1) / np.sqrt(trials)


@pytest.mark.parametrize(
    "v, n, p, cutoff",
    [
        (0.8, 3, 0.2, 0.6),    # above the cutoff
        (0.95, 5, 0.1, 0.55),
        (0.7, 2, 0.4, 0.5),    # cutoff = reserve
        (0.6, 3, 0.2, 0.8),    # flat region: own value below the rivals' cutoff
        (0.9, 4, 1.0, 0.6),    # every rival reveal fails
        (0.7, 1, 0.3, 0.5),    # no rivals at all
        (0.4, 3, 0.2, 0.5),    # below the reserve: surplus 0
        (0.9, 3, 0.2, 0.3),    # cutoff below reserve is treated as the reserve
    ],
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


def test_benchmark_is_same_failure_rate_without_deposit():
    # At p = 0.3, failures alone cost far more than 10% of p = 0 revenue, but
    # with no deposit nobody drops out, so participation is fine.
    assert participation(n=2, p=0.3, C=0.0, config=Config()).ok


def test_huge_deposit_at_high_failure_rate_fails_participation():
    # p = 0.5, C = 1: expected forfeit 0.5 beats any gain (1 - p) * u(1) <= 0.25
    result = participation(n=2, p=0.5, C=1.0, config=Config())
    assert result.cutoff == 1.0 and result.mean_joiners == 0 and not result.ok


def test_high_value_bidders_still_join_when_rivals_vanish():
    # p = 0.3, C = 1: a value-1 bidder facing almost no rivals gains 0.7 * 0.5 = 0.35
    # > forfeit 0.3, so a few join, but far too few for participation_ok.
    result = participation(n=2, p=0.3, C=1.0, config=Config())
    assert 0.9 < result.cutoff < 1.0 and not result.ok


@pytest.mark.parametrize("n, p", [(2, 0.05), (3, 0.1), (5, 0.3), (2, 0.5)])
def test_revenue_and_joiners_never_rise_with_deposit(n, p):
    # SPEC §7 check 4 (common random numbers make this exact, not just within noise);
    # (2, 0.5) reaches the point where nobody joins.
    cells = [participation(n=n, p=p, C=C, config=Config()) for C in Config().C_grid]
    revenues = [c.revenue for c in cells]
    joiners = [c.mean_joiners for c in cells]
    assert revenues == sorted(revenues, reverse=True)
    assert joiners == sorted(joiners, reverse=True)


def test_cutoff_criterion_behind_flag():
    cfg = Config(participation_rule="cutoff")  # ok iff v_hat <= r + 0.05
    assert participation(n=2, p=0.0, C=0.5, config=cfg).ok          # v_hat = r
    assert not participation(n=2, p=0.3, C=1.0, config=cfg).ok      # v_hat = 1


# Ex-ante participation (ADR-0002): decide before knowing your value, so
# everyone joins iff (1 - p) * E[u(V)] >= p * C. Hand check at n = 2, p = 0.1:
# E[u(V)] = integral over [0.5, 1] of (1 - x)(0.1 + 0.9x) dx = 0.0875,
# so everyone joins iff C <= 0.9 * 0.0875 / 0.1 = 0.7875.
@pytest.mark.parametrize("C, everyone_joins", [(0.0, True), (0.78, True), (0.80, False)])
def test_ex_ante_all_or_nobody_joins_at_hand_worked_threshold(C, everyone_joins):
    config = Config(trials=2_000, participation_timing="ex_ante")
    result = participation(2, 0.1, C, config)
    assert result.mean_joiners == (2 if everyone_joins else 0)


# Winner regime (SPEC Phase 2): an honest winner also collects the deposits of
# rivals who joined but whose reveals failed. Closed form for that bonus:
# C * (n - 1) * p * (1 - cutoff) * G(v)^(n - 2) for v >= r.
def monte_carlo_bonus(v, n, p, cutoff, r, C, trials=400_000, seed=2):
    rng = np.random.default_rng(seed)
    rivals = rng.random((trials, n - 1))
    joined = rivals >= cutoff
    arrived = rng.random((trials, n - 1)) >= p
    best = np.where(joined & arrived, rivals, -np.inf).max(axis=1, initial=-np.inf)
    wins = (v >= r) & (v > best)
    bonus = np.where(wins, C * (joined & ~arrived).sum(axis=1), 0.0)
    return bonus.mean(), bonus.std(ddof=1) / np.sqrt(trials)


@pytest.mark.parametrize("v, n, p, cutoff", [
    (0.8, 3, 0.2, 0.6), (0.9, 5, 0.1, 0.0), (0.7, 2, 0.4, 0.5), (0.6, 3, 0.3, 0.8), (0.4, 3, 0.2, 0.5),
])
def test_winner_forfeit_bonus_matches_monte_carlo(v, n, p, cutoff):
    mean, se = monte_carlo_bonus(v, n, p, cutoff, 0.5, C=0.5)
    assert forfeit_bonus(v, n, p, cutoff, 0.5, C=0.5) == pytest.approx(mean, abs=3 * se + 1e-12)


@pytest.mark.parametrize("C, joins_winner, joins_burn", [(0.78, True, True), (1.0, True, False), (1.42, True, False), (1.44, False, False)])
def test_winner_bonus_raises_the_ex_ante_join_threshold(C, joins_winner, joins_burn):
    # n = 2, p = 0.1, everyone joins: the rival's deposit is forfeited w.p. 0.1
    # and I win it when my value is >= r (w.p. 0.5), so E[bonus] = 0.05 * C.
    # Joining needs 0.9 * (0.0875 + 0.05 * C) >= 0.1 * C  ->  C <= 0.07875 / 0.055 = 1.4318
    # (burn: C <= 0.7875)
    winner = Config(trials=2_000, participation_timing="ex_ante", forfeit_to="winner")
    burn = Config(trials=2_000, participation_timing="ex_ante")
    assert participation(2, 0.1, C, winner).mean_joiners == (2 if joins_winner else 0)
    assert participation(2, 0.1, C, burn).mean_joiners == (2 if joins_burn else 0)
