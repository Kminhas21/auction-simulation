"""Command line.

  python -m dra_sim.run --n 2 --p 0.1          one cell: mean revenue of honest auctions
  python -m dra_sim.run --phase 1 [--pilot]    full Phase 1 grid, both participation
                                               timings -> results/<timing>/*.csv
  python -m dra_sim.run --phase 2 [--pilot]    censorship x forfeit regimes -> results/f5_payoffs.csv

Rule (one cell): n honest bidders bid their value; each reveal fails with
probability p; print the mean revenue (and standard error) of the auction rule.
Phase 1: for every (n, p, C) find who joins and whether a shill pays, then
report the safe window and the breaking point p_max per n.
"""

import argparse
import shutil
import time
from dataclasses import replace

from dra_sim.cell import simulate_revenue
from dra_sim.censorship import STRATEGIES, forfeit_sweep
from dra_sim.config import Config
from dra_sim.deadline import deadline_sweep, optimal_deadline, window_width
from dra_sim.figures import _read
from dra_sim.robust import robust_breaking_point, robust_window
from dra_sim.sweeps import (estimate_large_n, large_n_sweep, off_grid, shill_curves, summarize, sweep,
                            write_p_max)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, nargs="+", default=None, help="number(s) of bidders")
    parser.add_argument("--p", type=float, help="reveal failure rate (one-cell mode)")
    parser.add_argument("--phase", type=int, choices=[1, 2], help="run the Phase 1 grid or the Phase 2 regime comparison")
    parser.add_argument("--pilot", action="store_true", help="20k trials + large-n estimate")
    parser.add_argument("--large-n", action="store_true",
                        help="phase 1: also run n = 10, 20, 50 if the estimate is under 30 min")
    parser.add_argument("--trials", type=int, default=None)
    args = parser.parse_args(argv)

    if args.phase == 1:
        run_phase1(args)
        return
    if args.phase == 2:
        if args.n:
            parser.error("--phase 2 runs n = 3 only (SPEC Phase 2); drop --n")
        run_phase2(args)
        return
    if args.p is None or args.n is None or len(args.n) != 1:
        parser.error("one-cell mode needs --n N --p P (or use --phase 1)")
    n, trials = args.n[0], args.trials or Config().trials
    if not 0 <= args.p <= 1 or n < 1 or trials < 2:
        parser.error("need 0 <= p <= 1, n >= 1, trials >= 2")
    mean, se = simulate_revenue(n, args.p, Config(trials=trials))
    print(f"n={n} p={args.p} revenue={mean:.4f} (s.e. {se:.4f})")


def run_phase1(args):
    """Run the grid once per participation timing (ADR-0002), each into its own
    results/<timing>/ folder, so the two settings never mix in one summary."""
    base = Config(trials=args.trials or (20_000 if args.pilot else 100_000))
    n_values = tuple(args.n) if args.n else base.n_values
    for timing in ("interim", "ex_ante"):
        config = replace(base, participation_timing=timing)
        out_dir = f"results/{timing}"
        # a new base run invalidates any earlier large-n results (F7, p_max.csv)
        shutil.rmtree(f"{out_dir}/large_n", ignore_errors=True)
        start = time.perf_counter()
        rows = sweep(config, n_values, out_dir=out_dir)
        shill_curves(config, n=2, out_dir=out_dir)
        print(f"[{timing}] {len(rows)} cells, {config.trials} trials, "
              f"{time.perf_counter() - start:.0f} s")
        windows, p_max = summarize(rows)
        for n in n_values:
            note = " (C* above C grid)" if off_grid(windows, n) else ""
            print(f"n={n}: p_max = {p_max[n]}{note}")
            for p in (0.0, 0.05, 0.1, 0.2):
                if (n, p) in windows:
                    w = windows[(n, p)]
                    print(f"   p={p:<4} C*={w['C_star']}  C_max={w['C_max']}  empty={w['empty']}")
        p_lo, p_hi = 0.02, 0.10  # SPEC Phase 3 default interval
        for n in n_values:
            try:
                robust = robust_window(rows, n, p_lo, p_hi)
            except ValueError:  # custom p_grid with no point in the interval
                print(f"   n={n}: robust window n/a (no grid p in [{p_lo}, {p_hi}])")
                continue
            span = f"C in [{robust[0]}, {robust[-1]}] ({len(robust)} deposits)" if robust else "empty"
            print(f"   n={n}: robust window for p in [{p_lo}, {p_hi}]: {span}; "
                  f"robust breaking point p_hi = {robust_breaking_point(rows, n, p_lo)}")
        deadline_rows = deadline_sweep(config, n_values, out_dir=out_dir)
        widths = window_width(deadline_rows, C_step=config.C_grid[1] - config.C_grid[0])
        print(f"   deadline: T* = {optimal_deadline(config):.2f} (minimizes bidder cost)")
        for n in n_values:
            # widest window; ties go to the shorter deadline
            width, T_window = max((w, -T) for (m, T), w in widths.items() if m == n)
            if width == 0:
                print(f"   n={n}: no deadline gives a safe window")
            else:
                print(f"   n={n}: T_window = {-T_window} (window width {width:.2f})")
        write_p_max(rows, f"{out_dir}/p_max.csv")
    if args.pilot:
        for n, minutes in estimate_large_n(base).items():
            print(f"estimate n={n} at 100k trials (one timing): {minutes:.1f} min")
    if args.large_n:
        large, message = large_n_sweep(base)
        print(message)
        if large is not None:
            for timing, large_rows in large.items():
                base_rows = _read(f"results/{timing}/phase1.csv")
                written = write_p_max(base_rows + large_rows, f"results/{timing}/p_max.csv")
                large_ns = {r["n"] for r in large_rows}
                for r in written:
                    if r["n"] in large_ns:
                        print(f"[{timing}] n={r['n']}: p_max = {r['p_max']} {r['note']}")



def run_phase2(args):
    """Auctioneer payoff by strategy x forfeit regime (n = 3, p = 0.1)."""
    config = Config(trials=args.trials or (20_000 if args.pilot else 100_000))
    start = time.perf_counter()
    rows = forfeit_sweep(config)
    print(f"[phase 2] {len(rows)} rows, {config.trials} trials, {time.perf_counter() - start:.0f} s")
    gain = {(r["regime"], r["C"], r["strategy"]): (r["gain"], r["gain_se"]) for r in rows}
    for regime in ("burn", "auctioneer", "winner"):
        for C in (0.5, 1.0):
            gains = "  ".join(f"{s}={gain[(regime, C, s)][0]:+.3f}+/-{gain[(regime, C, s)][1]:.3f}"
                              for s in STRATEGIES[1:])
            print(f"   {regime:<10} C={C}: gain over honest: {gains}")


if __name__ == "__main__":
    main()
