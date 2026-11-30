"""Phase 1 grid: for every (n, p, C), who joins and whether a shill pays.

Rule in plain English: at each cell, first find who joins (bidders assume no
shill), then ask whether any blind shill bid would profit given those joiners.
A cell is in the safe window when it is both deterred and participation_ok.
"""

import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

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


def _run(cell, config):
    return run_cell(*cell, config)


def sweep(config, n_values=None, out_dir="results", workers=None):
    """Run every (n, p, C) cell, in parallel processes, and write two CSVs:
    phase1.csv (results; identical for the same seed) and timing.csv (wall
    time per cell, which varies run to run, so it is kept separate)."""
    n_values = config.n_values if n_values is None else n_values
    cells = [(n, p, C) for n in n_values for p in config.p_grid for C in config.C_grid]
    workers = workers or max(1, (os.cpu_count() or 2) - 8)  # leave cores for the laptop
    if workers == 1:
        rows = [_run(cell, config) for cell in cells]
    else:
        with ProcessPoolExecutor(workers) as pool:
            rows = list(pool.map(partial(_run, config=config), cells, chunksize=8))

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    timing = [{"n": r["n"], "p": r["p"], "C": r["C"], "runtime_s": r.pop("runtime_s")} for r in rows]
    _write(out / "phase1.csv", rows)
    _write(out / "timing.csv", timing)
    return rows


def _write(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
