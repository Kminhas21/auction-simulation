"""Exact shill profit and revenue (#10), checked against independent sources:
closed forms worked out by hand and the Monte Carlo engine."""

import numpy as np
import pytest

from dra_sim.cell import simulate_revenue
from dra_sim.config import Config
from dra_sim.exact import exact_profit, exact_revenue
from dra_sim.shill import S_GRID, shill_check
from dra_sim.sweeps import run_cell

R = 0.5


@pytest.mark.parametrize("C", [0.0, 0.2, 0.5, 0.8])
@pytest.mark.parametrize("s", [0.3, 0.5, 0.55, 0.7, 0.95])
def test_one_bidder_matches_the_hand_formula(s, C):
    # one bidder, no failures: gain (s - r) when b > s, loss min(C, r) when r <= b < s
    expected = (s - R) * (1 - s - min(C, R)) if s > R else 0.0
    assert exact_profit(s, n=1, p=0.0, C=C, cutoff=0.0, r=R) == pytest.approx(expected, abs=1e-12)


@pytest.mark.parametrize("n,p,cutoff", [(2, 0.1, 0.6), (3, 0.2, 0.7), (5, 0.05, 0.55)])
def test_shill_at_the_cutoff_is_the_free_reserve(n, p, cutoff):
    # interim: nobody bids in [r, cutoff), so a shill at the cutoff never overshoots
    # and gains (cutoff - r) exactly when one joiner reveals: no C anywhere (ADR-0002)
    q = (1 - p) * (1 - cutoff)  # one bidder joins and reveals
    expected = (cutoff - R) * n * q * (1 - q) ** (n - 1)
    for C in (0.0, 0.5, 1.0):
        assert exact_profit(cutoff, n, p, C, cutoff, R) == pytest.approx(expected, abs=1e-12)


def test_vectorized_over_shill_bids():
    s = np.array([0.4, 0.6, 0.8])
    one_at_a_time = [exact_profit(x, 3, 0.1, 0.3, 0.0, R) for x in s]
    assert exact_profit(s, 3, 0.1, 0.3, 0.0, R) == pytest.approx(one_at_a_time, abs=1e-14)


CELLS = [(n, p, C, cutoff) for n in (2, 3, 5) for p in (0.0, 0.1, 0.3)
         for C, cutoff in ((0.2, 0.0), (0.6, 0.0), (0.4, 0.62))]


@pytest.mark.parametrize("n,p,C,cutoff", CELLS)
def test_matches_monte_carlo(n, p, C, cutoff):
    # 5 shill bids per cell at 4 s.e. keeps the chance of a false failure ~1% overall;
    # the small absolute slack covers samples that miss a rare loss (ADR-0003)
    mc = shill_check(n, p, C, Config(trials=50_000), cutoff=cutoff)
    for s in (0.52, 0.6, 0.7, 0.8, 0.9):
        i = int(np.argmin(np.abs(S_GRID - s)))
        exact = exact_profit(S_GRID[i], n, p, C, cutoff, R)
        assert abs(exact - mc.profit[i]) <= 4 * mc.se[i] + 5e-5, (s, exact, mc.profit[i], mc.se[i])


def test_two_bidder_revenue_is_five_twelfths():
    assert exact_revenue(2, 0.0, cutoff=0.0, r=R) == pytest.approx(5 / 12, abs=1e-12)


@pytest.mark.parametrize("n,p,cutoff", [(2, 0.1, 0.0), (3, 0.2, 0.6), (5, 0.05, 0.55), (2, 0.4, 0.8)])
def test_revenue_matches_monte_carlo(n, p, cutoff):
    mean, se = simulate_revenue(n, p, Config(trials=100_000), cutoff)
    assert abs(exact_revenue(n, p, cutoff, R) - mean) <= 4 * se


def test_revenue_ignores_bidders_below_the_reserve():
    # the C = 0 benchmark lets everyone join; bidders below r can never win anyway
    assert exact_revenue(3, 0.1, 0.0, R) == pytest.approx(exact_revenue(3, 0.1, R, R), abs=1e-12)


# Seam C: the grid cell uses the exact check (#10)


def test_one_bidder_is_deterred_exactly_from_the_reserve():
    # (s - r)(1 - s - min(C, r)) <= 0 for every s iff C >= r: no grid-step bias left
    config = Config(trials=2_000)
    assert not run_cell(1, 0.0, 0.48, config)["deterred"]
    assert run_cell(1, 0.0, 0.5, config)["deterred"]


def test_the_cell_no_longer_depends_on_the_seed():
    a = run_cell(3, 0.05, 0.6, Config(trials=2_000, seed=1))
    b = run_cell(3, 0.05, 0.6, Config(trials=2_000, seed=2026))
    a.pop("runtime_s"), b.pop("runtime_s")
    assert a == b


def test_twenty_bidders_with_a_full_deposit_are_deterred():
    # Monte Carlo called this cell profitable on 4 of 12 seeds (rare-event noise);
    # a shill with C >= s acts like a higher reserve, which only loses at r = 0.5
    row = run_cell(20, 0.0, 1.0, Config(trials=2_000))
    assert row["deterred"] and row["max_shill_profit"] <= 1e-12


def test_f2_curves_are_the_exact_profit(tmp_path):
    from dra_sim.participation import participation
    from dra_sim.sweeps import F2_CASES, shill_curves
    config = Config(trials=2_000)
    rows = shill_curves(config, n=2, out_dir=tmp_path)
    p, C = F2_CASES[0]
    cutoff = participation(2, p, C, config).cutoff
    first = [r for r in rows if r["p"] == p and r["C"] == C]
    assert [r["profit"] for r in first] == pytest.approx(list(exact_profit(S_GRID, 2, p, C, cutoff, R)), abs=1e-14)
    assert all(r["se"] == 0.0 for r in first)


def test_refinement_finds_the_free_reserve_kink_between_grid_bids():
    # interim cutoff 0.6123 is off the 0.005 grid; profit peaks exactly at the cutoff
    from dra_sim.exact import exact_shill_check
    n, p, c = 3, 0.1, 0.6123
    q = (1 - p) * (1 - c)
    result = exact_shill_check(n, p, 0.8, Config(), cutoff=c)
    assert result.max_profit == pytest.approx((c - R) * n * q * (1 - q) ** (n - 1), abs=1e-8)


def test_exact_check_refuses_other_forfeit_rules():
    from dataclasses import replace
    from dra_sim.exact import exact_shill_check
    with pytest.raises(ValueError):
        exact_shill_check(2, 0.1, 0.5, replace(Config(), forfeit_to="winner"), cutoff=0.0)
