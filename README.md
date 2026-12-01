# FairCheck: an intersectional performance audit toolkit

[![tests](https://github.com/canSysl/miniProject1/actions/workflows/tests.yml/badge.svg)](https://github.com/canSysl/miniProject1/actions/workflows/tests.yml)

A small, reusable test suite for checking performance differences of a binary
classifier across groups and their intersections (for example sex x race).
SEN3999 Mini Project, Fall 2026-2027.

The name is short for "fairness check". FairCheck measures differences between
groups; it does not certify that a model is fair (see `INTERPRETING.md`).

Authors: Kadircan Soysal (2101945), Mervan Ay (2103574)

## Requirements

- Python 3.10 or newer
- pandas and NumPy for the toolkit; scikit-learn, matplotlib and Fairlearn for the
  case study, the tests and the cross-check

```
pip install -r requirements.txt
```

## Files

| File | Purpose |
|---|---|
| `faircheck.py` | The toolkit (library functions and command-line interface) |
| `INTERPRETING.md` | How to read a report, with a checklist |
| `tests/test_faircheck.py` | Unit tests (30 tests) |
| `gap_detection_experiment.py` | Controlled simulation: is an injected subgroup gap detected? |
| `adult_case_study.py` | Case study on the UCI Adult dataset (downloads it from OpenML) |
| `crosscheck_fairlearn.py` | Compares our group metrics with Fairlearn's `MetricFrame` |
| `results/` | Predictions, group tables, gap tables, reports and figure from the case study |

## Quick start

Your CSV needs one column with the true label (0/1), one with the prediction (0/1),
and one column per group attribute.

```
python faircheck.py results/adult_logreg_predictions.csv --label y_true --pred y_pred --attrs sex race --bootstrap 200 -o report.md
```

The command prints a Markdown report and exits with code 1 if any check is
flagged (2 for invalid input, e.g. a missing column or a label/prediction
column that is not 0/1), so it can be used as a test step in a pipeline.
Read `INTERPRETING.md` before acting on the result.

Add `--json report.json` to also write the result (overall verdict, settings, every
check, with intervals when `--bootstrap` is used, small groups and rows with
missing attributes) as JSON for other tools.

## What is checked

For the whole set, every attribute and every intersection of attributes:
error rate, true positive rate (TPR), false positive rate (FPR) and selection rate.

| Check | Compared groups | Flag when |
|---|---|---|
| error-rate gap | groups with at least `--min-n` rows (default 30) | largest difference > `--max-gap` (default 0.05) |
| TPR gap | ... and at least `--min-count` positives (default 10) | largest difference > `--max-gap` |
| FPR gap | ... and at least `--min-count` negatives (default 10) | largest difference > `--max-gap` |
| selection-rate ratio | groups with at least `--min-n` rows | lowest / highest < `--min-ratio` (default 0.8, the "four-fifths" rule) |

With `--bootstrap N`, every check gets a 95% bootstrap interval, and checks whose
interval contains the threshold are marked `uncertain`.

## Reproduce

```
python -m unittest discover -s tests
python gap_detection_experiment.py
python adult_case_study.py
python crosscheck_fairlearn.py
```

The unit tests and a command-line smoke test run on GitHub Actions (Python 3.10 to
3.12) for every push to `main`. All scripts use fixed random seeds. The data is
downloaded to `data/`, which is not part of the repository. UCI Adult is licensed CC BY 4.0.
