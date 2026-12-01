"""Robust window when p is uncertain (SPEC Phase 3). No new simulation.

Rule in plain English: the designer only knows the failure rate lies somewhere
in [p_lo, p_hi]. A deposit is robust when it is safe (deters the shill and keeps
participation, see sweeps.is_safe) at every failure rate in that interval, so
it works whichever p turns out to be true. This matches SPEC's "C >= the
largest floor C*(p) and participation_ok at p_hi" when each known-p window is
an interval and the ceiling C_max falls as p rises; otherwise it is the
stricter, exact version. Robust deposits are always inside each known-p window.
"""

from dra_sim.sweeps import is_safe


def robust_window(rows, n, p_lo, p_hi):
    """Sorted deposits safe at every grid p in [p_lo, p_hi] (rows from phase1.csv)."""
    inside = [r for r in rows if int(r["n"]) == n and p_lo - 1e-9 <= r["p"] <= p_hi + 1e-9]
    by_p = {}
    for r in inside:
        by_p.setdefault(r["p"], set())
        if is_safe(r):
            by_p[r["p"]].add(r["C"])
    if not by_p:
        raise ValueError(f"no rows for n = {n} with p in [{p_lo}, {p_hi}]")
    return sorted(set.intersection(*by_p.values()))


def robust_breaking_point(rows, n, p_lo):
    """Smallest p_hi whose interval [p_lo, p_hi] leaves no robust deposit (None if
    the grid never gets there): the uncertain-p analogue of p_max."""
    p_his = sorted({r["p"] for r in rows if int(r["n"]) == n and r["p"] >= p_lo - 1e-9})
    return next((p_hi for p_hi in p_his if not robust_window(rows, n, p_lo, p_hi)), None)
