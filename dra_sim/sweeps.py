"""Phase 1 grid: for every (n, p, C), who joins and whether a shill pays.

Rule in plain English: at each cell, first find who joins (bidders assume no
shill), then ask whether any blind shill bid would profit given those joiners.
A cell is in the safe window when it is both deterred and participation_ok.
"""

import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path

from dra_sim.participation import participation
from dra_sim.shill import S_GRID, shill_check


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


def has_bidders(row):
    """Some joiner's reveal can arrive: expected revealed joiners > 0. An
    auction where nobody joins, or (at p = 1) nobody's reveal ever arrives,
    trivially has no profitable shill and passes the revenue rule (0 >= 0),
    but it is not a working auction."""
    return row["mean_joiners"] * (1 - row["p"]) > 0


def is_safe(row):
    """A deposit is safe when it deters the shill and keeps participation_ok
    in a working auction (has_bidders)."""
    return row["deterred"] and row["participation_ok"] and has_bidders(row)


def summarize(rows):
    """Safe window per (n, p) and breaking point p_max per n (SPEC §2.7).

    C_star = smallest deposit that is deterred in a working auction (has_bidders);
    C_max = largest deposit with participation_ok (None if there is none).
    The window is empty when no deposit is safe (is_safe); p_max is the
    smallest p with an empty window.
    """
    cells = {}
    for r in rows:
        cells.setdefault((r["n"], r["p"]), []).append(r)
    windows = {}
    for key, group in cells.items():
        deterred = [r["C"] for r in group if r["deterred"] and has_bidders(r)]
        ok = [r["C"] for r in group if r["participation_ok"]]
        windows[key] = {
            "C_star": min(deterred, default=None),
            "C_max": max(ok, default=None),
            "empty": not any(is_safe(r) for r in group),
        }
    p_max = {}
    for n, p in sorted(windows):
        w = windows[(n, p)]
        # empty at p = 0 because nothing on the grid deters (bidders would
        # still join): without failures a window exists (F&W Thm 4.1), so C*
        # is above the C grid. A grid limit, not a breaking point: p_max None
        w["off_grid"] = p == 0 and w["empty"] and w["C_star"] is None and w["C_max"] is not None
        if w["off_grid"]:
            p_max[n] = None
            continue
        if p_max.get(n) is None and w["empty"] and not off_grid(windows, n):
            p_max[n] = p
        p_max.setdefault(n, None)
    return windows, p_max


def off_grid(windows, n):
    """True when n's window is empty at the smallest p because C* lies above the C grid."""
    return any(w.get("off_grid") for (m, _), w in windows.items() if m == n)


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


F2_CASES = [(p, C) for p in (0.0, 0.1) for C in (0.1, 0.3, 0.5)]  # SPEC §5 figure F2


def shill_curves(config, n, out_dir="results"):
    """Shill profit for every s at the F2 cells, written to f2_curves.csv."""
    rows = []
    for p, C in F2_CASES:
        cutoff = participation(n, p, C, config).cutoff
        result = shill_check(n, p, C, config, cutoff=cutoff)
        rows += [{"n": n, "p": p, "C": C, "s": float(s), "profit": float(pr), "se": float(se)}
                 for s, pr, se in zip(S_GRID, result.profit, result.se)]
    _write(Path(out_dir) / "f2_curves.csv", rows)
    return rows


def estimate_large_n(config, n_values=(10, 20, 50), final_trials=100_000, workers=None):
    """Time a few real cells per large n at the final trial count and scale up
    to the full p x C grid (SPEC §6). Returns total minutes per n."""
    workers = workers or max(1, (os.cpu_count() or 2) - 8)
    final = replace(config, trials=final_trials)
    cells = len(config.p_grid) * len(config.C_grid)
    minutes = {}
    for n in n_values:
        rows = [run_cell(n, p, C, final) for p, C in ((0.05, 0.3), (0.2, 0.6), (0.4, 0.9))]
        per_cell = sum(r["runtime_s"] for r in rows) / len(rows)
        minutes[n] = per_cell * cells / workers / 60
    return minutes


def _estimate_at_own_trials(config, n_values):
    return estimate_large_n(config, n_values, final_trials=config.trials)


def large_n_sweep(config, n_values=(10, 20, 50), budget_minutes=30, estimator=_estimate_at_own_trials,
                  root="results", workers=None):
    """Timing gate, then the large-n grid (SPEC §6): estimate the run time for
    both participation timings first; over budget, run nothing and say so.
    Otherwise write results/<timing>/large_n/phase1.csv for each timing.
    Returns ({timing: rows} or None, message)."""
    total = 2 * sum(estimator(config, n_values).values())  # interim + ex_ante
    if total > budget_minutes:
        return None, (f"large-n estimate {total:.0f} min > budget {budget_minutes} min: "
                      "not run, ask Kabir")
    rows = {}
    for timing in ("interim", "ex_ante"):
        out = Path(root) / timing / "large_n"
        rows[timing] = sweep(replace(config, participation_timing=timing), n_values, out, workers)
    return rows, f"large-n run done (estimate was {total:.1f} min)"


def write_p_max(rows, path):
    """Breaking point p_max per n (blank when the window never closes on the grid,
    or when C* lies above the C grid: see summarize). Returns the written rows."""
    windows, p_max = summarize(rows)
    top_C = max(r["C"] for r in rows)
    out = [{"n": int(n), "p_max": p,
            "note": f"C* above C grid (max {float(top_C)})" if off_grid(windows, n) else ""}
           for n, p in sorted(p_max.items())]
    _write(Path(path), out)
    return out
