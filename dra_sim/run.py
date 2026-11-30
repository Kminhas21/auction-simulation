"""Command line.

  python -m dra_sim.run --n 2 --p 0.1          one cell: mean revenue of honest auctions
  python -m dra_sim.run --phase 1 [--pilot]    full Phase 1 grid -> results/*.csv

Rule (one cell): n honest bidders bid their value; each reveal fails with
probability p; print the mean revenue (and standard error) of the auction rule.
Phase 1: for every (n, p, C) find who joins and whether a shill pays, then
report the safe window and the breaking point p_max per n.
"""

import argparse
import time

from dra_sim.cell import simulate_revenue
from dra_sim.config import Config
from dra_sim.sweeps import estimate_large_n, shill_curves, summarize, sweep


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, nargs="+", default=None, help="number(s) of bidders")
    parser.add_argument("--p", type=float, help="reveal failure rate (one-cell mode)")
    parser.add_argument("--phase", type=int, choices=[1], help="run the Phase 1 grid")
    parser.add_argument("--pilot", action="store_true", help="20k trials + large-n estimate")
    parser.add_argument("--trials", type=int, default=None)
    args = parser.parse_args(argv)

    if args.phase == 1:
        run_phase1(args)
        return
    if args.p is None or args.n is None or len(args.n) != 1:
        parser.error("one-cell mode needs --n N --p P (or use --phase 1)")
    n, trials = args.n[0], args.trials or Config().trials
    if not 0 <= args.p <= 1 or n < 1 or trials < 2:
        parser.error("need 0 <= p <= 1, n >= 1, trials >= 2")
    mean, se = simulate_revenue(n, args.p, Config(trials=trials))
    print(f"n={n} p={args.p} revenue={mean:.4f} (s.e. {se:.4f})")


def run_phase1(args):
    config = Config(trials=args.trials or (20_000 if args.pilot else 100_000))
    n_values = tuple(args.n) if args.n else config.n_values
    start = time.perf_counter()
    rows = sweep(config, n_values)
    shill_curves(config, n=2)
    print(f"{len(rows)} cells, {config.trials} trials, {time.perf_counter() - start:.0f} s")

    windows, p_max = summarize(rows)
    for n in n_values:
        print(f"n={n}: p_max = {p_max[n]}")
        for p in (0.0, 0.05, 0.1, 0.2):
            if (n, p) in windows:
                w = windows[(n, p)]
                print(f"   p={p:<4} C*={w['C_star']}  C_max={w['C_max']}  empty={w['empty']}")
    if args.pilot:
        for n, minutes in estimate_large_n(config).items():
            print(f"estimate n={n} at 100k trials: {minutes:.1f} min")


if __name__ == "__main__":
    main()
