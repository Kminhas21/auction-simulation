import math

import numpy as np
import pytest

from dra_sim.config import Config
from dra_sim.deadline import bidder_cost, deadline_sweep, fail_rate, optimal_deadline, window_width
from dra_sim.participation import participation, solve_cutoff
from dra_sim.shill import shill_check


def test_closed_form_deadline_matches_numeric_minimum_of_bidder_cost():
    config = Config()  # lam = 1, rho = 0.01 -> T* = ln(100) = 4.605
    T_grid = np.arange(0, 10.0001, 0.01)
    numeric = T_grid[np.argmin(bidder_cost(T_grid, 0.5, config))]
    assert optimal_deadline(config) == pytest.approx(math.log(100))
    assert abs(numeric - optimal_deadline(config)) <= 0.01


def test_no_interior_deadline_when_locking_costs_more_than_delay_saves():
    assert optimal_deadline(Config(lam=0.5, rho=0.5)) == 0.0
    assert optimal_deadline(Config(lam=0.2, rho=0.5)) == 0.0


# Lock-up cost in the join rule: (1 - p) * gain >= p * C + rho * C * T.
@pytest.mark.parametrize("C, everyone_joins", [(0.65, True), (0.66, False)])
def test_ex_ante_join_threshold_includes_lock_up_cost(C, everyone_joins):
    # n = 2, p = 0.1: E[u(V)] = 0.0875 (see test_participation), T = 2, rho = 0.01:
    # join iff 0.9 * 0.0875 >= (0.1 + 0.02) * C, i.e. C <= 0.65625.
    config = Config(trials=2_000, participation_timing="ex_ante", lockup_T=2.0)
    assert participation(2, 0.1, C, config).mean_joiners == (2 if everyone_joins else 0)


def test_lock_up_cost_alone_keeps_the_lowest_bidders_out():
    # p = 0, C = 0.5, T = 2: cost 0.01 for everyone. At n = 2 a bidder at the
    # cutoff wins only when the rival stays out (chance v_hat), so
    # u = (v_hat - 0.5) * v_hat = 0.01  ->  v_hat = (0.5 + sqrt(0.29)) / 2.
    config = Config(lockup_T=2.0)
    assert solve_cutoff(2, 0.0, 0.5, config) == pytest.approx((0.5 + math.sqrt(0.29)) / 2, abs=1e-6)


def test_shill_deposit_pays_no_lock_up_cost():
    """Documented simplification (SPEC §4.2): for the same joiners, the shill's
    profit does not depend on how long deposits stay locked."""
    base, locked = Config(trials=5_000), Config(trials=5_000, lockup_T=5.0)
    a = shill_check(2, 0.1, 0.3, base, cutoff=0.6).profit
    b = shill_check(2, 0.1, 0.3, locked, cutoff=0.6).profit
    assert np.array_equal(a, b)


def test_window_width_counts_safe_deposits_per_deadline():
    def row(T, C, deterred, ok, joiners=1.0):
        return {"n": 2, "T": T, "p": 0.1, "C": C, "deterred": deterred, "participation_ok": ok,
                "mean_joiners": joiners}

    rows = [
        # T = 1: C = 0.5 and 1.0 are both safe -> width 2 steps of 0.5
        row(1.0, 0.0, False, True), row(1.0, 0.5, True, True), row(1.0, 1.0, True, True),
        # T = 4: only C = 0.5 is safe; C = 1.0 empties the auction
        row(4.0, 0.0, False, True), row(4.0, 0.5, True, True), row(4.0, 1.0, True, False, 0.0),
    ]
    assert window_width(rows, C_step=0.5) == {(2, 1.0): 1.0, (2, 4.0): 0.5}


def test_deadline_sweep_writes_one_row_per_cell_with_its_deadline(tmp_path):
    config = Config(trials=1_000, C_grid=(0.0, 0.5), T_grid=(0.0, 3.0))
    rows = deadline_sweep(config, n_values=(2,), out_dir=tmp_path, workers=1)
    text = (tmp_path / "deadline.csv").read_text().splitlines()
    assert text[0].startswith("T,n,p,C,") and len(text) == 1 + 2 * 2
    assert {round(r["p"], 4) for r in rows} == {1.0, round(math.exp(-3), 4)}
    cost = (tmp_path / "deadline_cost.csv").read_text().splitlines()
    assert cost[0] == "T,p,K_per_C" and len(cost) > 100  # fine T grid for the smooth curve


def test_zero_deadline_means_every_reveal_fails_and_nobody_joins():
    assert solve_cutoff(2, float(fail_rate(0.0, Config())), 0.5, Config()) == 1.0
