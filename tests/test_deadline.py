import math

import numpy as np
import pytest

from dra_sim.config import Config
from dra_sim.deadline import bidder_cost, optimal_deadline


def test_closed_form_deadline_matches_numeric_minimum_of_bidder_cost():
    config = Config()  # lam = 1, rho = 0.01 -> T* = ln(100) = 4.605
    T_grid = np.arange(0, 10.0001, 0.01)
    numeric = T_grid[np.argmin(bidder_cost(T_grid, 0.5, config))]
    assert optimal_deadline(config) == pytest.approx(math.log(100))
    assert abs(numeric - optimal_deadline(config)) <= 0.01


def test_no_interior_deadline_when_locking_costs_more_than_delay_saves():
    assert optimal_deadline(Config(lam=0.5, rho=0.5)) == 0.0
    assert optimal_deadline(Config(lam=0.2, rho=0.5)) == 0.0
