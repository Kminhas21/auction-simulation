"""Who joins the auction (SPEC §2.4, §2.6).

Rule in plain English: a bidder who knows their value v joins iff the expected
gain beats the expected forfeit: (1 - p) * u(v) >= p * C. Here u(v) is the
expected surplus of a bidder whose reveal arrives. Low-value bidders drop out
first, because p * C is the same for everyone while u(v) is tiny near the
reserve. Bidders assume no shill (a deterred auctioneer does not shill).

u(v) comes from the payoff identity: in a second-price auction with reserve r,
surplus = integral from r to v of the chance of winning at that bid. One rival
beats a bid x only if it joined (value >= cutoff), its reveal arrived, and its
value is above x, so it fails to beat x with chance
    G(x) = 1 - (1 - p) * (1 - max(x, cutoff)),
and with n - 1 independent rivals the chance of winning at x is G(x)^(n - 1).
"""

from typing import NamedTuple

from scipy.integrate import quad
from scipy.optimize import brentq

from dra_sim.exact import exact_revenue


class Participation(NamedTuple):
    cutoff: float        # v_hat
    mean_joiners: float  # expected number of bidders who join: n * (1 - v_hat)
    revenue: float
    revenue_se: float
    ok: bool             # participation_ok


def expected_surplus(v, n, p, cutoff, r):
    """u(v): exact integral of G(x)^(n-1) from r to v (0 if v <= r)."""
    if v <= r:
        return 0.0
    cutoff = max(cutoff, r)  # nobody below the reserve can win, so joining there changes nothing
    m = n - 1
    g_flat = 1 - (1 - p) * (1 - cutoff)  # G is constant below the cutoff
    flat = (min(v, cutoff) - r) * g_flat**m if cutoff > r else 0.0
    if v <= cutoff:
        return flat
    if p == 1:  # no rival ever shows up
        return flat + (v - cutoff)
    # above the cutoff G is linear in x with slope (1 - p)
    rise = (1 - (1 - p) * (1 - v)) ** (m + 1) - g_flat ** (m + 1)
    return flat + rise / ((m + 1) * (1 - p))


def forfeit_bonus(v, n, p, cutoff, r, C):
    """Winner regime only: expected forfeits an honest bidder with value v
    collects, given its own reveal arrived. It wins iff v >= r and no rival
    beats v (chance G(v) each); each rival that joined (value >= cutoff) but
    failed (chance q = p * (1 - cutoff)) adds C to the prize. Summing over the
    n - 1 rivals: C * (n - 1) * q * G(v)^(n - 2)."""
    if v < r or n < 2:
        return 0.0
    q = p * (1 - cutoff)
    g = 1 - (1 - p) * (1 - max(v, cutoff))
    return C * (n - 1) * q * g ** (n - 2)


def solve_cutoff(n, p, C, config):
    """Symmetric equilibrium cutoff v_hat: bidders with value >= v_hat join.

    u(v) depends on how many rivals join, which depends on everyone's u(v).
    In equilibrium the bidder sitting exactly at the cutoff just breaks even
    when every rival uses that same cutoff:
        (1 - p) * u(v_hat; rivals' cutoff = v_hat) = p * C.
    The left side rises with v_hat (a higher own value and fewer rivals), so
    there is exactly one solution. (Iterating "guess a cutoff, re-solve"
    oscillates instead: fewer rivals pushes the next guess back down.)
    Returns 1.0 when nobody gains enough to join.

    Deadline variant (SPEC §4.2): with config.lockup_T = T > 0 a joiner also
    pays rho * C * T for keeping the deposit locked, so the cost side becomes
    p * C + rho * C * T (lockup_T = 0 is the Phase 1 baseline).

    Winner regime (SPEC Phase 2): forfeits are paid to the winner, so the gain
    side also includes forfeit_bonus.

    Ex-ante timing (ADR-0002): bidders choose before seeing their value, so all
    face the same average gain E[u(V)] = integral of u(v) over [r, 1] (rivals
    all join; a joiner whose value turns out below r still risks the forfeit
    but never wins, so u = 0 there). Everyone joins (cutoff 0) iff
    (1 - p) * E[u(V)] >= p * C, otherwise nobody does (cutoff 1). This is a
    cliff: revenue drops from full to zero at that one deposit. Past it,
    "nobody joins" is the outcome we pick, not a strict equilibrium (a lone
    joiner facing no rivals would gain more); see ADR-0002.
    """
    r = config.r
    cost = p * C + config.rho * C * config.lockup_T

    def gain(v, cutoff):  # what a revealed bidder with value v expects to win
        bonus = forfeit_bonus(v, n, p, cutoff, r, C) if config.forfeit_to == "winner" else 0.0
        return expected_surplus(v, n, p, cutoff, r) + bonus

    if config.participation_timing == "ex_ante":
        mean_gain, _ = quad(lambda v: gain(v, 0.0), r, 1.0)
        return 0.0 if (1 - p) * mean_gain >= cost else 1.0
    if cost == 0:  # joining costs nothing, so everyone above r joins
        return r

    def break_even(c):
        # Without the winner bonus this rises with c (one root). The bonus falls
        # as c rises, so brentq then returns a root; on our grid (C <= 1,
        # p <= 0.5, n <= 5) break_even stays increasing (checked numerically).
        return (1 - p) * gain(c, c) - cost

    return 1.0 if break_even(1.0) < 0 else brentq(break_even, r, 1.0, xtol=1e-9)


def participation(n, p, C, config):
    """Who joins at (p, C), the revenue that follows, and participation_ok.

    participation_ok (SPEC §2.6): revenue stays within eps of the revenue at the
    same p with no deposit, so it measures only the harm the deposit causes
    (reveal failures alone already cost revenue). The "cutoff" rule instead
    asks that only bidders below r + delta drop out.
    """
    cutoff = solve_cutoff(n, p, C, config)
    rev, se = exact_revenue(n, p, cutoff, config.r), 0.0  # exact (#10): nothing sampled
    if config.participation_rule == "cutoff":
        ok = cutoff <= config.r + config.delta
    else:
        benchmark = exact_revenue(n, p, 0.0, config.r)
        ok = rev >= (1 - config.eps) * benchmark
    return Participation(cutoff, n * (1 - cutoff), rev, se, bool(ok))
