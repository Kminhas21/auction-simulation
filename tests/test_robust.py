import pytest

from dra_sim.config import Config
from dra_sim.robust import robust_window
from dra_sim.sweeps import is_safe, sweep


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
