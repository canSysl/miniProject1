"""Cross-check: compare our group metrics with Fairlearn's MetricFrame on the same predictions.

For every prediction file in results/, the script computes error rate, TPR, FPR
and selection rate per group with both tools, for sex, race and sex x race, and
reports the largest absolute difference.

Usage:
    python crosscheck_fairlearn.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from fairlearn.metrics import (MetricFrame, false_positive_rate, selection_rate,
                               true_positive_rate)
from sklearn.metrics import accuracy_score

import intersectional_audit as audit

ATTRS = ["sex", "race"]
METRICS = {
    "error_rate": lambda y, p: 1 - accuracy_score(y, p),
    "tpr": true_positive_rate,
    "fpr": false_positive_rate,
    "selection_rate": selection_rate,
}


def main() -> None:
    for path in sorted(Path("results").glob("adult_*_predictions.csv")):
        df = pd.read_csv(path)
        ours = audit.group_table(df, "y_true", "y_pred", ATTRS, min_n=1)
        worst = 0.0
        compared = undefined_mismatch = 0
        for attrs in (["sex"], ["race"], ["sex", "race"]):
            frame = MetricFrame(metrics=METRICS, y_true=df["y_true"], y_pred=df["y_pred"],
                                sensitive_features=df[attrs])
            theirs = frame.by_group.reset_index()
            theirs["group"] = theirs[attrs].apply(
                lambda r: " & ".join(f"{a}={r[a]}" for a in attrs), axis=1)
            level = ours[ours["level"] == " x ".join(attrs)]
            merged = level.merge(theirs, on="group", suffixes=("_ours", "_fairlearn"))
            assert len(merged) == len(level), f"group mismatch in {path.name} {attrs}"
            for metric in METRICS:
                a, b = merged[f"{metric}_ours"], merged[f"{metric}_fairlearn"]
                both = a.notna() & b.notna()
                undefined_mismatch += int((a.isna() != b.isna()).sum())
                worst = max(worst, float(np.abs(a[both] - b[both]).max()))
                compared += int(both.sum())
        print(f"{path.name}: {compared} group-metric values compared, "
              f"largest absolute difference {worst:.2e}, "
              f"undefined in only one tool: {undefined_mismatch}")


if __name__ == "__main__":
    main()
