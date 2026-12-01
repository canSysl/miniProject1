"""Controlled check of the intersectional audit: does it find a gap we inject on purpose?

We simulate predictions for two binary attributes (A/B and X/Y, four equal
subgroups) with a base error rate of 10%, then add `delta` extra error only in
the subgroup B & Y. Because the gap exists in one intersection only, the
single-attribute view sees roughly half of it. For each delta we repeat the
simulation with many seeds and count how often the error-rate gap is flagged at
the single-attribute level and at the intersectional level.

Usage:
    python gap_detection_experiment.py [--runs 100] [--n 4000]
"""
import argparse

import numpy as np
import pandas as pd

import intersectional_audit


def simulate(n, delta, seed, base_error=0.10):
    rng = np.random.default_rng(seed)
    a = rng.choice(["A", "B"], n)
    b = rng.choice(["X", "Y"], n)
    y = (rng.random(n) < 0.3).astype(int)
    error_prob = np.where((a == "B") & (b == "Y"), base_error + delta, base_error)
    flip = rng.random(n) < error_prob
    return pd.DataFrame({"y": y, "p": np.where(flip, 1 - y, y), "a": a, "b": b})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument("--n", type=int, default=4000)
    parser.add_argument("--max-gap", type=float, default=0.05)
    args = parser.parse_args()

    print(f"n={args.n}, runs={args.runs}, max_gap={args.max_gap}")
    print(f"{'delta':>6} {'single-attribute flagged':>26} {'intersectional flagged':>24}")
    for delta in [0.0, 0.025, 0.05, 0.10, 0.20]:
        single = inter = 0
        for seed in range(args.runs):
            table = intersectional_audit.group_table(simulate(args.n, delta, seed), "y", "p", ["a", "b"])
            gaps = intersectional_audit.disparities(table, max_gap=args.max_gap)
            err = gaps[gaps["metric"] == "error_rate"].set_index("level")["flag"]
            single += bool(err.get("a", False) or err.get("b", False))
            inter += bool(err.get("a x b", False))
        print(f"{delta:>6.3f} {single / args.runs:>26.2f} {inter / args.runs:>24.2f}")


if __name__ == "__main__":
    main()
