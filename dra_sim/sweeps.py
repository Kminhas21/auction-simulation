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
