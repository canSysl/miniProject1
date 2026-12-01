"""intersectional_audit: disaggregated and intersectional performance audit for binary classifiers.

Following Gender Shades (Buolamwini & Gebru, 2018) and the disaggregated
evaluation recommended by Model Cards (Mitchell et al., 2019), the audit reports
performance for every single attribute AND for every intersection of attributes,
because a gap that hides in the single-attribute view can appear in a subgroup.

Usage:
    python intersectional_audit.py predictions.csv --label y_true --pred y_pred --attrs sex race
                        [--min-n 30] [--max-gap 0.05] [--min-ratio 0.8] [-o report.md]
"""
from __future__ import annotations

import argparse
import sys
from itertools import combinations

import numpy as np
import pandas as pd

GAP_METRICS = ["error_rate", "tpr", "fpr"]


def rates(y_true, y_pred) -> dict:
    y = np.asarray(y_true).astype(int)
    p = np.asarray(y_pred).astype(int)
    tp = int(((y == 1) & (p == 1)).sum())
    fp = int(((y == 0) & (p == 1)).sum())
    tn = int(((y == 0) & (p == 0)).sum())
    fn = int(((y == 1) & (p == 0)).sum())
    n = len(y)

    def div(a, b):
        return a / b if b else float("nan")

    return {
        "n": n,
        "positives": tp + fn,
        "error_rate": div(fp + fn, n),
        "tpr": div(tp, tp + fn),
        "fpr": div(fp, fp + tn),
        "selection_rate": div(tp + fp, n),
    }


def group_table(df: pd.DataFrame, label: str, pred: str, attrs: list[str], min_n: int = 30) -> pd.DataFrame:
    """Metrics for the whole set, each attribute, and each intersection of attributes."""
    rows = [{"level": "overall", "group": "all", **rates(df[label], df[pred])}]
    for k in range(1, len(attrs) + 1):
        for combo in combinations(attrs, k):
            for key, part in df.groupby(list(combo), observed=True):
                key = key if isinstance(key, tuple) else (key,)
                name = " & ".join(f"{a}={v}" for a, v in zip(combo, key))
                rows.append({"level": " x ".join(combo), "group": name, **rates(part[label], part[pred])})
    table = pd.DataFrame(rows)
    table["small"] = table["n"] < min_n
    return table


def disparities(table: pd.DataFrame, max_gap: float = 0.05, min_ratio: float = 0.8) -> pd.DataFrame:
    """Largest gap per level and metric among groups that are large enough to compare."""
    rows = []
    for level, part in table[(table["level"] != "overall") & ~table["small"]].groupby("level", sort=False):
        for metric in GAP_METRICS + ["selection_rate"]:
            values = part[["group", metric]].dropna()
            if len(values) < 2:
                continue
            worst = values.loc[values[metric].idxmax() if metric in ("error_rate", "fpr") else values[metric].idxmin()]
            best = values.loc[values[metric].idxmin() if metric in ("error_rate", "fpr") else values[metric].idxmax()]
            if metric == "selection_rate":
                low, high = values[metric].min(), values[metric].max()
                score = low / high if high else float("nan")
                flagged = score < min_ratio
                kind = "ratio"
            else:
                score = abs(worst[metric] - best[metric])
                flagged = score > max_gap
                kind = "gap"
            rows.append({"level": level, "metric": metric, "kind": kind, "value": score,
                         "worst_group": worst["group"], "best_group": best["group"], "flag": bool(flagged)})
    return pd.DataFrame(rows, columns=["level", "metric", "kind", "value", "worst_group", "best_group", "flag"])


def bootstrap_gap(df, label, pred, attrs, metric="error_rate", min_n=30, n_boot=200, seed=0):
    """95% bootstrap interval of the largest gap in `metric` across groups of `attrs`."""
    rng = np.random.default_rng(seed)
    gaps = []
    for _ in range(n_boot):
        sample = df.iloc[rng.integers(0, len(df), len(df))]
        values = [rates(part[label], part[pred])[metric]
                  for _, part in sample.groupby(list(attrs), observed=True) if len(part) >= min_n]
        values = [v for v in values if not np.isnan(v)]
        if len(values) >= 2:
            gaps.append(max(values) - min(values))
    return float(np.percentile(gaps, 2.5)), float(np.percentile(gaps, 97.5))


def markdown_table(frame: pd.DataFrame, digits: int = 3) -> str:
    def fmt(v):
        if isinstance(v, float):
            return "-" if np.isnan(v) else f"{v:.{digits}f}"
        return str(v)
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join(lines)


def build_report(table: pd.DataFrame, gaps: pd.DataFrame, settings: dict) -> str:
    flagged = gaps[gaps["flag"]]
    small = table[table["small"]]
    parts = [
        "# Intersectional audit report",
        "Settings: " + ", ".join(f"{k}={v}" for k, v in settings.items()),
        f"Result: {'FLAGGED' if len(flagged) else 'PASS'} ({len(flagged)} of {len(gaps)} checks flagged)",
        "## Group metrics", markdown_table(table),
        "## Disparities", markdown_table(gaps),
    ]
    if len(small):
        parts += ["## Groups too small to compare",
                  ", ".join(f"{g} (n={n})" for g, n in zip(small["group"], small["n"]))]
    return "\n\n".join(parts) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="intersectional_audit", description="Disaggregated and intersectional audit.")
    parser.add_argument("csv", help="CSV with true labels, predictions and group attributes")
    parser.add_argument("--label", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--attrs", nargs="+", required=True)
    parser.add_argument("--min-n", type=int, default=30, help="minimum group size to compare (default 30)")
    parser.add_argument("--max-gap", type=float, default=0.05, help="largest allowed rate gap (default 0.05)")
    parser.add_argument("--min-ratio", type=float, default=0.8, help="smallest allowed selection-rate ratio (default 0.8)")
    parser.add_argument("-o", "--output", help="write the Markdown report to this file")
    args = parser.parse_args(argv)

    df = pd.read_csv(args.csv)
    missing = [c for c in [args.label, args.pred, *args.attrs] if c not in df.columns]
    if missing:
        print(f"error: columns not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    table = group_table(df, args.label, args.pred, args.attrs, args.min_n)
    gaps = disparities(table, args.max_gap, args.min_ratio)
    report = build_report(table, gaps, {"min_n": args.min_n, "max_gap": args.max_gap, "min_ratio": args.min_ratio})
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
    print(report)
    return 1 if gaps["flag"].any() else 0


if __name__ == "__main__":
    sys.exit(main())
