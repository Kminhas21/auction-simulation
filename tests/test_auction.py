import numpy as np

from dra_sim.auction import revenue


def test_winner_pays_second_highest_revealed_bid():
    bids = np.array([[0.9, 0.7]])
    revealed = np.array([[True, True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.7]


def test_reveal_failure_removes_bid_so_winner_pays_reserve():
    bids = np.array([[0.9, 0.7]])
    revealed = np.array([[True, False]])  # the 0.7 bidder's reveal failed
    assert revenue(bids, revealed, r=0.5).tolist() == [0.5]


def test_failed_top_bidder_hands_win_to_runner_up():
    bids = np.array([[0.9, 0.7, 0.6]])
    revealed = np.array([[False, True, True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.6]


def test_no_sale_when_no_revealed_bid_reaches_reserve():
    bids = np.array([[0.4, 0.3], [0.9, 0.8]])
    revealed = np.array([[True, True], [False, False]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.0, 0.0]


def test_tied_top_bids_pay_the_tied_value():
    bids = np.array([[0.8, 0.8]])
    revealed = np.array([[True, True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.8]


def test_bid_exactly_at_reserve_wins_at_reserve():
    bids = np.array([[0.5, 0.2]])
    revealed = np.array([[True, True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.5]


def test_failed_top_bidder_with_runner_up_below_reserve_is_no_sale():
    bids = np.array([[0.9, 0.4]])
    revealed = np.array([[False, True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.0]


def test_lone_bidder_pays_reserve():
    bids = np.array([[0.8]])
    revealed = np.array([[True]])
    assert revenue(bids, revealed, r=0.5).tolist() == [0.5]
