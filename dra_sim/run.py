"""Command line: python -m dra_sim.run --n 2 --p 0.1

Prints the expected revenue of honest auctions at one grid cell.
"""

import argparse

from dra_sim.cell import simulate_revenue
from dra_sim.config import Config


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, required=True, help="number of bidders")
    parser.add_argument("--p", type=float, required=True, help="reveal failure rate")
    parser.add_argument("--trials", type=int, default=Config().trials)
    args = parser.parse_args(argv)

    mean, se = simulate_revenue(args.n, args.p, Config(trials=args.trials))
    print(f"n={args.n} p={args.p} revenue={mean:.4f} (s.e. {se:.4f})")


if __name__ == "__main__":
    main()
