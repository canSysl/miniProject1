# Intersectional Audit Toolkit

A small, reusable test suite for checking performance differences of a binary
classifier across groups and their intersections (for example sex x race).
SEN3999 Mini Project, Fall 2026-2027.

Authors: Kadircan Soysal (2101945), Mervan Ay (2103574)

## Requirements

- Python 3.10 or newer
- pandas, numpy (toolkit); scikit-learn, matplotlib (case study and tests)

```
pip install pandas numpy scikit-learn matplotlib
```

## Files

| File | Purpose |
|---|---|
| `intersectional_audit.py` | The toolkit (library functions and command-line interface) |
| `tests/test_intersectional_audit.py` | Unit tests (13 tests) |
| `gap_detection_experiment.py` | Controlled simulation: is an injected subgroup gap detected? |
| `adult_case_study.py` | Case study on the UCI Adult dataset (downloads it from OpenML) |
| `results/` | Predictions, group tables, gap tables, reports and figure from the case study |

## Quick start

Your CSV needs one column with the true label (0/1), one with the prediction (0/1),
and one column per group attribute.

```
python intersectional_audit.py results/adult_logreg_predictions.csv --label y_true --pred y_pred --attrs sex race -o report.md
```

The command prints a Markdown report and exits with code 1 if any check is
flagged, so it can be used as a test step in a pipeline.

## What is checked

For the whole set, every attribute and every intersection of attributes:
error rate, true positive rate (TPR), false positive rate (FPR) and selection rate.
Groups with fewer than `--min-n` rows (default 30) are reported but not compared.

| Check | Flag when |
|---|---|
| error rate gap, TPR gap, FPR gap | largest difference between groups > `--max-gap` (default 0.05) |
| selection-rate ratio | lowest / highest selection rate < `--min-ratio` (default 0.8, the "four-fifths" rule) |

`bootstrap_gap()` gives a 95% bootstrap interval for a gap.

## Reproduce

```
python -m unittest discover -s tests
python gap_detection_experiment.py
python adult_case_study.py
```
