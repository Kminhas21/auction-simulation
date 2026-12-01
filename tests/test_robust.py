import pytest

from dra_sim.config import Config
from dra_sim.robust import robust_breaking_point, robust_window
from dra_sim.sweeps import summarize, sweep


def row(p, C, deterred, ok):
    return {"n": 2, "p": p, "C": C, "deterred": deterred, "participation_ok": ok, "mean_joiners": 1.0}


def test_robust_deposits_are_safe_at_every_failure_rate_in_the_interval():
    rows = [
        # p = 0.02: safe for C in {0.4, 0.6, 0.8}
        row(0.02, 0.2, False, True), row(0.02, 0.4, True, True),
        row(0.02, 0.6, True, True), row(0.02, 0.8, True, True),
        # p = 0.06: floor rises to 0.6, ceiling falls to 0.6
        row(0.06, 0.2, False, True), row(0.06, 0.4, False, True),
        row(0.06, 0.6, True, True), row(0.06, 0.8, True, False),
        # p = 0.20 lies outside the interval and must be ignored
        row(0.20, 0.6, False, False),
    ]
    assert robust_window(rows, n=2, p_lo=0.02, p_hi=0.06) == [0.6]
    assert robust_window(rows, n=2, p_lo=0.02, p_hi=0.02) == [0.4, 0.6, 0.8]
    assert robust_window(rows, n=2, p_lo=0.06, p_hi=0.06) == [0.6]


def test_robust_window_is_empty_when_no_deposit_survives_the_whole_interval():
    rows = [row(0.02, 0.4, True, True), row(0.06, 0.4, False, True)]
    assert robust_window(rows, n=2, p_lo=0.02, p_hi=0.06) == []


def test_robust_window_sits_inside_every_known_p_window_of_a_real_sweep(tmp_path):
    from dra_sim.figures import _read  # reads the CSV back: no new simulation

    config = Config(trials=5_000, participation_timing="ex_ante",
                    p_grid=(0.0, 0.02, 0.04, 0.06, 0.08, 0.1), C_grid=tuple(i / 10 for i in range(11)))
    sweep(config, n_values=(2,), out_dir=tmp_path, workers=1)
    rows = _read(tmp_path / "phase1.csv")
    windows, _ = summarize(rows)
    found_any = False
    for p_lo, p_hi in [(0.02, 0.02), (0.02, 0.06), (0.0, 0.1), (0.04, 0.08)]:
        robust = robust_window(rows, 2, p_lo, p_hi)
        found_any |= bool(robust)
        for (n, p), w in windows.items():
            if p_lo - 1e-9 <= p <= p_hi + 1e-9 and robust:
                # inside the known-p window [C*, C_max] at every p in the interval
                assert not w["empty"] and w["C_star"] <= robust[0] and robust[-1] <= w["C_max"]
    assert found_any  # the property is not vacuous
    with pytest.raises(ValueError):
        robust_window(rows, 2, 0.3, 0.4)  # interval outside the grid


def test_robust_breaking_point_is_first_p_hi_with_no_robust_deposit():
    rows = [
        row(0.02, 0.4, True, True), row(0.02, 0.6, True, True),
        row(0.04, 0.4, False, True), row(0.04, 0.6, True, True),  # 0.6 survives [0.02, 0.04]
        row(0.06, 0.4, True, True), row(0.06, 0.6, True, False),  # nothing survives [0.02, 0.06]
        row(0.08, 0.4, True, True), row(0.08, 0.6, True, True),   # safe alone, but not robust
    ]
    assert robust_breaking_point(rows, n=2, p_lo=0.02) == 0.06
    assert robust_breaking_point(rows[:4], n=2, p_lo=0.02) is None  # never breaks on this grid
