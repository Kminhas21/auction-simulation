"""Phase 1 grid: for every (n, p, C), who joins and whether a shill pays.

Rule in plain English: at each cell, first find who joins (bidders assume no
shill), then ask whether any blind shill bid would profit given those joiners.
A cell is in the safe window when it is both deterred and participation_ok.
"""

import time

from dra_sim.participation import participation
from dra_sim.shill import shill_check


def run_cell(n, p, C, config):
    """One CSV row for one grid cell."""
    start = time.perf_counter()
    joiners = participation(n, p, C, config)
    shill = shill_check(n, p, C, config, cutoff=joiners.cutoff)
    return {
        "n": n,
        "p": p,
        "C": C,
        "cutoff": joiners.cutoff,
        "mean_joiners": joiners.mean_joiners,
        "revenue": float(joiners.revenue),
        "revenue_se": float(joiners.revenue_se),
        "best_s": float(shill.best_s),
        "max_shill_profit": float(shill.max_profit),
        "deterred": shill.deterred,
        "participation_ok": joiners.ok,
        "runtime_s": time.perf_counter() - start,
    }


def summarize(rows):
    """Safe window per (n, p) and breaking point p_max per n (SPEC §2.7).

    C_star = smallest deposit that is deterred; C_max = largest deposit with
    participation_ok (None if there is none). The window is empty when no
    deposit is both; p_max is the smallest p with an empty window.
    """
    cells = {}
    for r in rows:
        cells.setdefault((r["n"], r["p"]), []).append(r)
    windows = {}
    for key, group in cells.items():
        deterred = [r["C"] for r in group if r["deterred"]]
        ok = [r["C"] for r in group if r["participation_ok"]]
        windows[key] = {
            "C_star": min(deterred, default=None),
            "C_max": max(ok, default=None),
            "empty": not any(r["deterred"] and r["participation_ok"] for r in group),
        }
    p_max = {}
    for n, p in sorted(windows):
        p_max.setdefault(n, None)
        if p_max[n] is None and windows[(n, p)]["empty"]:
            p_max[n] = p
    return windows, p_max
