"""FairCheck: disaggregated and intersectional performance audit for binary classifiers.

Following Gender Shades (Buolamwini & Gebru, 2018) and the disaggregated
evaluation recommended by Model Cards (Mitchell et al., 2019), the audit reports
performance for every single attribute AND for every intersection of attributes,
because a gap that hides in the single-attribute view can appear in a subgroup.

Usage:
    python faircheck.py predictions.csv --label y_true --pred y_pred --attrs sex race
                        [--min-n 30] [--min-count 10] [--max-gap 0.05] [--min-ratio 0.8]
                        [--bootstrap 200] [--seed 0] [-o report.md] [--json report.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations

import numpy as np
import pandas as pd

GAP_METRICS = ["error_rate", "tpr", "fpr"]
HIGHER_IS_WORSE = {"error_rate", "fpr"}
# TPR is computed from the positive rows only and FPR from the negative rows only,
# so a group is compared on these metrics only when that count is large enough.
DENOMINATOR = {"tpr": "positives", "fpr": "negatives"}


def validate_input(df: pd.DataFrame, label: str, pred: str, attrs: list[str]) -> list[str]:
    """Problems that make an audit of `df` meaningless; an empty list means the input is usable.

    The label and prediction columns must hold only 0 and 1: any other value would be
    counted silently as a negative (or fail deep inside the metric code).
    """
    missing = [c for c in [label, pred, *attrs] if c not in df.columns]
    if missing:
        return [f"columns not found: {', '.join(missing)}"]
    if df.empty:
        return ["the input has no rows"]
    problems = []
    for column in dict.fromkeys([label, pred]):
        values = df[column]
        if values.isna().any():
            problems.append(f"column '{column}' has {int(values.isna().sum())} missing values")
        bad = values.dropna()
        bad = bad[~bad.isin([0, 1])]
        if len(bad):
            examples = ", ".join(map(repr, bad.unique()[:3].tolist()))
            problems.append(f"column '{column}' must contain only 0 and 1 (found {examples})")
    return problems


def missing_attribute_counts(df: pd.DataFrame, attrs: list[str]) -> dict[str, int]:
    """Rows with a missing value per attribute (only attributes with at least one).

    Such rows count in the overall row but are left out of every group that uses the
    attribute, because pandas' groupby drops missing keys.
    """
    counts = {a: int(df[a].isna().sum()) for a in attrs}
    return {a: n for a, n in counts.items() if n}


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
        "negatives": fp + tn,
        "error_rate": div(fp + fn, n),
        "tpr": div(tp, tp + fn),
        "fpr": div(fp, fp + tn),
        "selection_rate": div(tp + fp, n),
    }


def _level_rows(df: pd.DataFrame, label: str, pred: str, combo) -> list[dict]:
    rows = []
    for key, part in df.groupby(list(combo), observed=True):
        key = key if isinstance(key, tuple) else (key,)
        name = " & ".join(f"{a}={v}" for a, v in zip(combo, key))
        rows.append({"level": " x ".join(combo), "group": name, **rates(part[label], part[pred])})
    return rows


def group_table(df: pd.DataFrame, label: str, pred: str, attrs: list[str], min_n: int = 30) -> pd.DataFrame:
    """Metrics for the whole set, each attribute, and each intersection of attributes."""
    rows = [{"level": "overall", "group": "all", **rates(df[label], df[pred])}]
    for k in range(1, len(attrs) + 1):
        for combo in combinations(attrs, k):
            rows += _level_rows(df, label, pred, combo)
    table = pd.DataFrame(rows)
    table["small"] = table["n"] < min_n
    return table


def _statistic(part: pd.DataFrame, metric: str, min_count: int):
    """Largest gap (or selection-rate ratio) among the groups that are comparable on `metric`.

    Returns (value, worst_group, best_group, groups_compared), or None if fewer than two
    groups can be compared.
    """
    ok = ~part["small"] & part[metric].notna()
    if metric in DENOMINATOR:
        ok &= part[DENOMINATOR[metric]] >= min_count
    values = part[ok]
    if len(values) < 2:
        return None
    if metric in HIGHER_IS_WORSE:
        worst, best = values[metric].idxmax(), values[metric].idxmin()
    else:
        worst, best = values[metric].idxmin(), values[metric].idxmax()
    if metric == "selection_rate":
        high = values.loc[best, metric]
        value = values.loc[worst, metric] / high if high else float("nan")
    else:
        value = abs(values.loc[worst, metric] - values.loc[best, metric])
    return value, values.loc[worst, "group"], values.loc[best, "group"], len(values)


def disparities(table: pd.DataFrame, max_gap: float = 0.05, min_ratio: float = 0.8,
                min_count: int = 10) -> pd.DataFrame:
    """Largest gap per level and metric among groups that are large enough to compare."""
    rows = []
    for level, part in table[table["level"] != "overall"].groupby("level", sort=False):
        for metric in GAP_METRICS + ["selection_rate"]:
            stat = _statistic(part, metric, min_count)
            if stat is None:
                continue
            value, worst, best, compared = stat
            kind = "ratio" if metric == "selection_rate" else "gap"
            flagged = value < min_ratio if kind == "ratio" else value > max_gap
            rows.append({"level": level, "metric": metric, "kind": kind, "value": value,
                         "worst_group": worst, "best_group": best,
                         "groups_compared": compared, "flag": bool(flagged)})
    return pd.DataFrame(rows, columns=["level", "metric", "kind", "value", "worst_group",
                                       "best_group", "groups_compared", "flag"])


def bootstrap_interval(df, label, pred, attrs, metric="error_rate", min_n=30, min_count=10,
                       n_boot=200, seed=0):
    """95% bootstrap interval of the statistic `disparities` reports for `attrs` and `metric`."""
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_boot):
        sample = df.iloc[rng.integers(0, len(df), len(df))]
        part = pd.DataFrame(_level_rows(sample, label, pred, attrs))
        part["small"] = part["n"] < min_n
        stat = _statistic(part, metric, min_count)
        if stat is not None and not np.isnan(stat[0]):
            values.append(stat[0])
    if not values:
        return float("nan"), float("nan")
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def add_intervals(df, label, pred, gaps, max_gap=0.05, min_ratio=0.8, min_n=30, min_count=10,
                  n_boot=200, seed=0) -> pd.DataFrame:
    """Add a bootstrap interval to every check and mark checks whose interval contains the threshold."""
    gaps = gaps.copy()
    intervals = [bootstrap_interval(df, label, pred, row.level.split(" x "), row.metric,
                                    min_n, min_count, n_boot, seed) for row in gaps.itertuples()]
    gaps["ci_low"] = [low for low, _ in intervals]
    gaps["ci_high"] = [high for _, high in intervals]
    threshold = np.where(gaps["kind"] == "ratio", min_ratio, max_gap)
    gaps["uncertain"] = (gaps["ci_low"] <= threshold) & (threshold <= gaps["ci_high"])
    return gaps


def markdown_table(frame: pd.DataFrame, digits: int = 3) -> str:
    def fmt(v):
        if isinstance(v, float):
            return "-" if np.isnan(v) else f"{v:.{digits}f}"
        return str(v)
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join(lines)


def build_report(table: pd.DataFrame, gaps: pd.DataFrame, settings: dict,
                 missing: dict[str, int] | None = None) -> str:
    flagged = gaps[gaps["flag"]]
    result = f"Result: {'FLAGGED' if len(flagged) else 'PASS'} ({len(flagged)} of {len(gaps)} checks flagged"
    if "uncertain" in gaps:
        result += f"; uncertain, i.e. interval contains the threshold: {int(gaps['uncertain'].sum())}"
    parts = [
        "# FairCheck audit report",
        "Settings: " + ", ".join(f"{k}={v}" for k, v in settings.items()),
        result + ")",
        "## Group metrics", markdown_table(table),
        "## Disparities", markdown_table(gaps),
    ]
    small = table[table["small"]]
    if len(small):
        parts += ["## Groups too small to compare",
                  ", ".join(f"{g} (n={n})" for g, n in zip(small["group"], small["n"]))]
    if missing:
        parts += ["## Rows with missing attribute values",
                  ", ".join(f"{a}: {n} rows" for a, n in missing.items()) + ". These rows are part of "
                  "the overall metrics but are left out of every group that uses the attribute."]
    parts += ["## How to read this report",
              "A flag means that a difference is larger than the chosen threshold. It is a reason to "
              "investigate, not proof of unfair treatment, and a PASS is not proof of fairness. TPR is only "
              "compared for groups with at least min_count positives and FPR for groups with at least "
              "min_count negatives. See INTERPRETING.md."]
    return "\n\n".join(parts) + "\n"


def json_summary(table: pd.DataFrame, gaps: pd.DataFrame, settings: dict,
                 missing: dict[str, int] | None = None) -> dict:
    """The audit result as plain JSON-serialisable data, for pipelines and other tools.

    Undefined values (NaN) become null, so the output is strict JSON.
    """
    small = table[table["small"]]
    return {
        "result": "FLAGGED" if gaps["flag"].any() else "PASS",
        "checks_flagged": int(gaps["flag"].sum()),
        "checks_total": len(gaps),
        "settings": settings,
        "checks": json.loads(gaps.to_json(orient="records")),
        "small_groups": [{"group": g, "n": int(n)} for g, n in zip(small["group"], small["n"])],
        "missing_attribute_rows": missing or {},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="faircheck", description="FairCheck: disaggregated and intersectional audit.")
    parser.add_argument("csv", help="CSV with true labels, predictions and group attributes")
    parser.add_argument("--label", required=True)
    parser.add_argument("--pred", required=True)
    parser.add_argument("--attrs", nargs="+", required=True)
    parser.add_argument("--min-n", type=int, default=30, help="minimum group size to compare (default 30)")
    parser.add_argument("--min-count", type=int, default=10,
                        help="minimum positives for TPR and negatives for FPR (default 10)")
    parser.add_argument("--max-gap", type=float, default=0.05, help="largest allowed rate gap (default 0.05)")
    parser.add_argument("--min-ratio", type=float, default=0.8, help="smallest allowed selection-rate ratio (default 0.8)")
    parser.add_argument("--bootstrap", type=int, default=0, metavar="N",
                        help="add 95%% bootstrap intervals from N resamples (default 0: off)")
    parser.add_argument("--seed", type=int, default=0, help="random seed for the bootstrap (default 0)")
    parser.add_argument("-o", "--output", help="write the Markdown report to this file")
    parser.add_argument("--json", metavar="PATH", help="also write the result as JSON to this file")
    args = parser.parse_args(argv)

    df = pd.read_csv(args.csv)
    problems = validate_input(df, args.label, args.pred, args.attrs)
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 2
    table = group_table(df, args.label, args.pred, args.attrs, args.min_n)
    gaps = disparities(table, args.max_gap, args.min_ratio, args.min_count)
    settings = {"min_n": args.min_n, "min_count": args.min_count, "max_gap": args.max_gap,
                "min_ratio": args.min_ratio}
    if args.bootstrap:
        gaps = add_intervals(df, args.label, args.pred, gaps, args.max_gap, args.min_ratio,
                             args.min_n, args.min_count, args.bootstrap, args.seed)
        settings.update(bootstrap=args.bootstrap, seed=args.seed)
    missing = missing_attribute_counts(df, args.attrs)
    report = build_report(table, gaps, settings, missing)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(json_summary(table, gaps, settings, missing), f, indent=2)
            f.write("\n")
    print(report)
    return 1 if gaps["flag"].any() else 0


if __name__ == "__main__":
    sys.exit(main())
