import pytest

from dra_sim.config import Config
from dra_sim.sweeps import run_cell


def test_reserve_sized_deposit_without_failures_is_deterred_and_keeps_everyone():
    row = run_cell(n=2, p=0.0, C=0.6, config=Config())
    assert row["deterred"] and row["participation_ok"]
    assert row["cutoff"] == 0.5 and row["mean_joiners"] == pytest.approx(1.0)


def test_no_deposit_invites_a_shill():
    row = run_cell(n=2, p=0.0, C=0.0, config=Config())
    assert not row["deterred"] and row["max_shill_profit"] > 0 and 0.5 < row["best_s"] < 1
