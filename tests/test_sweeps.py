import pytest

from dra_sim.config import Config
from dra_sim.sweeps import large_n_sweep, run_cell, summarize, sweep, write_p_max


def test_reserve_sized_deposit_without_failures_is_deterred_and_keeps_everyone():
    row = run_cell(n=2, p=0.0, C=0.6, config=Config())
    assert row["deterred"] and row["participation_ok"]
    assert row["cutoff"] == 0.5 and row["mean_joiners"] == pytest.approx(1.0)


def test_no_deposit_invites_a_shill():
    row = run_cell(n=2, p=0.0, C=0.0, config=Config())
    assert not row["deterred"] and row["max_shill_profit"] > 0 and 0.5 < row["best_s"] < 1


def row(n, p, C, deterred, ok, joiners=1.0):
    return {"n": n, "p": p, "C": C, "deterred": deterred, "participation_ok": ok,
            "mean_joiners": joiners}


def test_summary_finds_window_edges_and_breaking_point():
    rows = [
        # p = 0: deterred from C = 0.5, everyone fine -> window [0.5, 1.0]
        row(2, 0.0, 0.0, False, True), row(2, 0.0, 0.5, True, True), row(2, 0.0, 1.0, True, True),
        # p = 0.1: deterred from 0.5 but only C = 0 keeps participation -> empty
        row(2, 0.1, 0.0, False, True), row(2, 0.1, 0.5, True, False), row(2, 0.1, 1.0, True, False),
        # n = 3 never closes
        row(3, 0.0, 0.0, False, True), row(3, 0.0, 0.5, True, True),
    ]
    windows, p_max = summarize(rows)
    assert windows[(2, 0.0)] == {"C_star": 0.5, "C_max": 1.0, "empty": False, "off_grid": False}
    assert windows[(2, 0.1)] == {"C_star": 0.5, "C_max": 0.0, "empty": True, "off_grid": False}
    assert p_max == {2: 0.1, 3: None}


def test_deposit_that_empties_the_auction_is_not_a_floor():
    """With nobody joining no shill can profit, but that deposit deters nothing."""
    windows, _ = summarize([row(2, 0.4, 0.5, False, False), row(2, 0.4, 1.0, True, False, joiners=0.0)])
    assert windows[(2, 0.4)]["C_star"] is None


def test_never_deterred_cell_has_no_floor_and_an_empty_window():
    windows, p_max = summarize([row(2, 0.2, 0.0, False, True), row(2, 0.2, 1.0, False, True)])
    assert windows[(2, 0.2)] == {"C_star": None, "C_max": 1.0, "empty": True, "off_grid": False}
    assert p_max == {2: 0.2}


TINY = Config(trials=2_000, p_grid=(0.0, 0.1), C_grid=(0.0, 0.5, 1.0))
COLUMNS = (
    "n,p,C,cutoff,mean_joiners,revenue,revenue_se,best_s,max_shill_profit,deterred,participation_ok"
)


def test_sweep_writes_deterministic_csv_and_separate_timing(tmp_path):
    first = sweep(TINY, n_values=(2,), out_dir=tmp_path / "a", workers=1)
    second = sweep(TINY, n_values=(2,), out_dir=tmp_path / "b", workers=2)
    a = (tmp_path / "a" / "phase1.csv").read_text()
    assert a.splitlines()[0] == COLUMNS and len(a.splitlines()) == 1 + 2 * 3
    assert a == (tmp_path / "b" / "phase1.csv").read_text()  # same seed, any worker count
    assert (tmp_path / "a" / "timing.csv").read_text().startswith("n,p,C,runtime_s")
    assert len(first) == len(second) == 6


def test_ex_ante_has_a_safe_window_where_interim_has_none():
    """ADR-0002: at n = 2, p = 0.05 a deposit near the reserve deters the shill
    and keeps everyone under ex-ante timing; under interim timing the
    free-reserve shill leaves no deposit that is both."""
    cells = [(2, 0.05, C) for C in (0.3, 0.4, 0.5, 0.6, 0.7)]
    ex_ante = Config(trials=20_000, participation_timing="ex_ante")
    interim = Config(trials=20_000)
    windows, _ = summarize([run_cell(*cell, ex_ante) for cell in cells])
    assert not windows[(2, 0.05)]["empty"]
    windows, _ = summarize([run_cell(*cell, interim) for cell in cells])
    assert windows[(2, 0.05)]["empty"]


def test_empty_auction_is_never_a_safe_window():
    """At p = 1 nobody's reveal arrives: revenue 0 passes the revenue rule
    (0 >= 0.9 * 0) and nothing deters, but an empty auction is not safe."""
    windows, _ = summarize([row(2, 1.0, 0.0, True, True, joiners=1.0),  # joins, never arrives
                            row(2, 1.0, 0.5, True, True, joiners=0.0)])
    assert windows[(2, 1.0)]["empty"] and windows[(2, 1.0)]["C_star"] is None


def test_large_n_sweep_stops_when_the_estimate_exceeds_the_budget(tmp_path):
    slow = lambda config, n_values: {n: 20.0 for n in n_values}  # 20 min per n per timing
    rows, message = large_n_sweep(TINY, n_values=(10,), budget_minutes=30, estimator=slow, root=tmp_path)
    assert rows is None and "40" in message and "30" in message
    assert not any(tmp_path.iterdir())  # nothing was run or written


def test_large_n_sweep_runs_both_timings_within_budget(tmp_path):
    fast = lambda config, n_values: {n: 0.01 for n in n_values}
    rows, _ = large_n_sweep(TINY, n_values=(4,), budget_minutes=30, estimator=fast, root=tmp_path, workers=1)
    for timing in ("interim", "ex_ante"):
        assert (tmp_path / timing / "large_n" / "phase1.csv").exists()
        assert {r["n"] for r in rows[timing]} == {4}


def test_p_max_per_n_is_written_to_csv(tmp_path):
    rows = [row(2, 0.0, 0.5, True, True), row(2, 0.1, 0.5, True, False),
            row(10, 0.0, 0.5, True, True), row(10, 0.1, 0.5, True, True)]
    write_p_max(rows, tmp_path / "p_max.csv")
    assert (tmp_path / "p_max.csv").read_text().splitlines() == ["n,p_max,note", "2,0.1,", "10,,"]


def test_window_empty_without_failures_is_reported_as_a_grid_limit(tmp_path):
    # n = 20: no deposit up to the top of the C grid deters the shill even at
    # p = 0, so the floor C* lies above the grid; that is not a breaking point
    rows = [row(20, 0.0, 1.0, False, True), row(20, 0.1, 1.0, False, True)]
    write_p_max(rows, tmp_path / "p_max.csv")
    assert (tmp_path / "p_max.csv").read_text().splitlines() == [
        "n,p_max,note", "20,,C* above C grid (max 1.0)"]


def test_nobody_joining_at_p_zero_is_not_called_a_grid_limit(tmp_path):
    # empty at p = 0 because participation fails, not because nothing deters
    rows = [row(20, 0.0, 1.0, True, False), row(20, 0.1, 1.0, True, False)]
    write_p_max(rows, tmp_path / "p_max.csv")
    assert (tmp_path / "p_max.csv").read_text().splitlines() == ["n,p_max,note", "20,0.0,"]
