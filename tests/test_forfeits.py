"""Phase 2: where forfeited deposits go (SPEC Phase 2, ADR-0001).

Hand cases: two revealed bids 0.9 and 0.7, k failed honest joiners whose
deposits were forfeited, reserve 0.5.
"""

import numpy as np
import pytest

from dra_sim.auction import revenue
from dra_sim.censorship import NO_SHILL, STRATEGIES, best_censored_payoff, forfeit_sweep
from dra_sim.config import Config
from dra_sim.shill import shill_check, shill_payoff

BIDS = np.array([[0.9, 0.7]])
BOTH = np.array([[True, True]])
LOW = np.array([[0.4, 0.3]])  # no real bid reaches the reserve


@pytest.mark.parametrize(
    "forfeit_to, s, C, k, expected",
    [
        # burn: forfeits vanish, the Phase 1 table is unchanged
        ("burn", 0.95, 0.3, 2, 0.4),        # overshoot: conceal, 0.7 - 0.3
        ("burn", 0.8, 0.3, 2, 0.8),         # sweet spot
        # auctioneer: every forfeit (its own shill's too) comes back to it
        ("auctioneer", 0.95, 0.3, 2, 1.3),  # conceal for free: 0.7 + 2 * 0.3
        ("auctioneer", 0.95, 0.9, 0, 0.7),  # even a huge deposit costs nothing
        ("auctioneer", 0.8, 0.3, 1, 1.1),   # sweet spot 0.8 + 0.3
        # winner: the shill identity wins by revealing and collects k * C
        ("winner", 0.95, 0.3, 2, 0.6),      # max(0.7 - 0.3, 2 * 0.3)
        ("winner", 0.95, 0.3, 0, 0.4),      # nothing to collect: as burn
        ("winner", 0.8, 0.3, 2, 0.8),       # sweet spot: the real winner collects
    ],
)
def test_auctioneer_payoff_by_forfeit_regime(forfeit_to, s, C, k, expected):
    got = shill_payoff(BIDS, BOTH, s, C, r=0.5, failed=np.array([k]), forfeit_to=forfeit_to)
    assert got.tolist() == pytest.approx([expected])


@pytest.mark.parametrize("forfeit_to, s, expected", [
    ("burn", 0.8, 0.0),
    ("winner", 0.8, 0.9),        # shill >= r wins the no-sale auction, collects 3 * 0.3
    ("winner", 0.4, 0.0),        # shill below the reserve cannot win: forfeits burned
    ("auctioneer", 0.8, 0.9),    # forfeits arrive anyway
])
def test_no_real_bid_above_reserve_by_regime(forfeit_to, s, expected):
    got = shill_payoff(LOW, BOTH, s, 0.3, r=0.5, failed=np.array([3]), forfeit_to=forfeit_to)
    assert got.tolist() == pytest.approx([expected])


# Censorship (SPEC Phase 2): after seeing the reveals, the auctioneer may block
# any subset of honest reveals; a blocked reveal counts as a failure (forfeit).
FOUR = np.array([[0.9, 0.7, 0.6, 0.55]])
ALL4 = np.ones((1, 4), dtype=bool)
NONE = np.array([0])


def test_burn_censoring_never_raises_revenue():
    rng = np.random.default_rng(7)
    bids = rng.uniform(size=(2_000, 4))
    revealed = rng.uniform(size=(2_000, 4)) > 0.2
    honest = revenue(bids, revealed, 0.5)
    best = best_censored_payoff(bids, revealed, np.zeros(2_000), NO_SHILL, 0.3, 0.5, "burn")
    assert np.allclose(best, honest)  # removing a bid never raises max(b2, r)


def test_auctioneer_regime_profits_from_censoring_losers():
    # SPEC's strategy, censor below the top two: revenue stays 0.7, plus
    # 0.6's and 0.55's deposits = 1.3. Censoring the runner-up too is better
    # when C > b2 - r: the winner pays the reserve 0.5, plus 3 * 0.3 = 1.4.
    best = best_censored_payoff(FOUR, ALL4, NONE, NO_SHILL, 0.3, 0.5, "auctioneer")
    assert best.tolist() == pytest.approx([1.4])
    cheap = best_censored_payoff(FOUR, ALL4, NONE, NO_SHILL, 0.1, 0.5, "auctioneer")
    assert cheap.tolist() == pytest.approx([0.7 + 2 * 0.1])  # C < b2 - r: keep the runner-up


def test_winner_regime_censor_all_lets_the_shill_collect_every_deposit():
    # censor all four, reveal a shill at 0.95: it wins and collects 4 * 0.3,
    # beating the honest 0.7 and the overshoot-conceal 0.7 - 0.3
    best = best_censored_payoff(FOUR, ALL4, NONE, 0.95, 0.3, 0.5, "winner")
    assert best.tolist() == pytest.approx([1.2])


@pytest.mark.parametrize("p, C", [(0.0, 0.1), (0.0, 0.5), (0.0, 1.0), (0.1, 1.0)])
def test_paying_the_auctioneer_deters_no_shill_at_any_deposit(p, C):
    assert not shill_check(2, p, C, Config(trials=20_000, forfeit_to="auctioneer")).deterred


def test_burning_deters_where_paying_the_auctioneer_does_not():
    assert shill_check(2, 0.0, 1.0, Config(trials=20_000)).deterred


def test_paying_the_winner_makes_a_bigger_deposit_a_bigger_prize_for_the_shill():
    config = Config(trials=20_000, forfeit_to="winner")
    small, large = (shill_check(2, 0.1, C, config) for C in (0.5, 1.0))
    assert not large.deterred
    assert large.max_profit > small.max_profit + 2 * (large.se.max() + small.se.max())
    assert shill_check(2, 0.1, 1.0, Config(trials=20_000)).max_profit < large.max_profit  # burn


def test_forfeit_sweep_writes_every_regime_and_strategy(tmp_path):
    config = Config(trials=1_000)
    rows = forfeit_sweep(config, n=3, p=0.1, C_values=(0.0, 0.5), out_dir=tmp_path)
    text = (tmp_path / "f5_payoffs.csv").read_text().splitlines()
    assert text[0] == "regime,C,strategy,payoff,se,gain,gain_se" and len(text) == 1 + 3 * 2 * 4
    by = {(r["regime"], r["C"], r["strategy"]): r["payoff"] for r in rows}
    for regime in ("burn", "auctioneer", "winner"):
        for C in (0.0, 0.5):
            honest, shill, censor, both = (by[(regime, C, s)] for s in STRATEGIES)
            # each strategy can always fall back to the simpler one on the same auctions
            assert censor >= honest - 1e-12 and both >= max(shill, censor) - 1e-12
    assert by[("burn", 0.5, "censor")] == pytest.approx(by[("burn", 0.5, "honest")])
    gain = {(r["regime"], r["C"], r["strategy"]): r["gain"] for r in rows}
    assert gain[("winner", 0.5, "shill+censor")] == pytest.approx(
        by[("winner", 0.5, "shill+censor")] - by[("winner", 0.5, "honest")])
    assert gain[("burn", 0.5, "honest")] == 0.0


def test_f5_is_drawn_from_its_csv(tmp_path):
    from dra_sim.figures import f5_forfeit_regimes

    forfeit_sweep(Config(trials=500), n=3, p=0.1, C_values=(0.0, 0.5, 1.0), out_dir=tmp_path)
    f5_forfeit_regimes(tmp_path / "f5_payoffs.csv", tmp_path / "figs")
    for ext in ("pdf", "png"):
        assert (tmp_path / "figs" / f"f5_forfeit_regimes.{ext}").stat().st_size > 0
