import io
import math
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import intersectional_audit  # noqa: E402


def toy_frame():
    # Group A: 4 rows, 1 error (a false negative). Group B: 4 rows, 2 errors (one FN, one FP).
    return pd.DataFrame({
        "y":    [1, 1, 0, 0, 1, 1, 0, 0],
        "p":    [1, 0, 0, 0, 1, 0, 1, 0],
        "sex":  ["A", "A", "A", "A", "B", "B", "B", "B"],
        "race": ["X", "Y", "X", "Y", "X", "Y", "X", "Y"],
    })


class RatesTests(unittest.TestCase):
    def test_hand_computed_rates(self):
        r = intersectional_audit.rates([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual(r["n"], 4)
        self.assertEqual(r["positives"], 2)
        self.assertAlmostEqual(r["error_rate"], 0.5)
        self.assertAlmostEqual(r["tpr"], 0.5)
        self.assertAlmostEqual(r["fpr"], 0.5)
        self.assertAlmostEqual(r["selection_rate"], 0.5)

    def test_undefined_rates_are_nan(self):
        r = intersectional_audit.rates([0, 0], [0, 1])
        self.assertTrue(math.isnan(r["tpr"]))
        self.assertAlmostEqual(r["fpr"], 0.5)

    def test_matches_sklearn_confusion_matrix(self):
        from sklearn.metrics import confusion_matrix
        y = [1, 0, 1, 1, 0, 0, 1, 0, 1, 0]
        p = [1, 1, 0, 1, 0, 0, 1, 1, 0, 0]
        tn, fp, fn, tp = confusion_matrix(y, p).ravel()
        r = intersectional_audit.rates(y, p)
        self.assertAlmostEqual(r["tpr"], tp / (tp + fn))
        self.assertAlmostEqual(r["fpr"], fp / (fp + tn))
        self.assertAlmostEqual(r["error_rate"], (fp + fn) / len(y))


class GroupTableTests(unittest.TestCase):
    def test_contains_overall_single_and_intersectional_groups(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=1)
        self.assertEqual(list(table["level"].unique()), ["overall", "sex", "race", "sex x race"])
        self.assertEqual(len(table), 1 + 2 + 2 + 4)
        self.assertIn("sex=B & race=X", set(table["group"]))

    def test_group_values(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex"], min_n=1).set_index("group")
        self.assertAlmostEqual(table.loc["sex=A", "error_rate"], 0.25)
        self.assertAlmostEqual(table.loc["sex=B", "error_rate"], 0.5)

    def test_small_groups_are_marked(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=3)
        self.assertTrue(table.loc[table["level"] == "sex x race", "small"].all())
        self.assertFalse(table.loc[table["level"] == "sex", "small"].any())


class DisparityTests(unittest.TestCase):
    def test_gap_and_flag(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        gaps = intersectional_audit.disparities(table, max_gap=0.2).set_index("metric")
        self.assertAlmostEqual(gaps.loc["error_rate", "value"], 0.25)
        self.assertEqual(gaps.loc["error_rate", "worst_group"], "sex=B")
        self.assertTrue(gaps.loc["error_rate", "flag"])
        self.assertFalse(intersectional_audit.disparities(table, max_gap=0.3).set_index("metric").loc["error_rate", "flag"])

    def test_selection_rate_ratio(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        row = intersectional_audit.disparities(table).set_index("metric").loc["selection_rate"]
        self.assertEqual(row["kind"], "ratio")
        self.assertAlmostEqual(row["value"], 0.25 / 0.5)
        self.assertTrue(row["flag"])

    def test_small_groups_are_excluded(self):
        table = intersectional_audit.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=3)
        gaps = intersectional_audit.disparities(table)
        self.assertNotIn("sex x race", set(gaps["level"]))

    def test_no_gap_when_groups_identical(self):
        df = pd.concat([toy_frame().assign(sex="A"), toy_frame().assign(sex="B")])
        table = intersectional_audit.group_table(df, "y", "p", ["sex"], min_n=1)
        self.assertFalse(intersectional_audit.disparities(table)["flag"].any())


class BootstrapAndCliTests(unittest.TestCase):
    def test_bootstrap_interval_is_ordered_and_reproducible(self):
        df = pd.concat([toy_frame()] * 20, ignore_index=True)
        a = intersectional_audit.bootstrap_gap(df, "y", "p", ["sex"], n_boot=50, min_n=1, seed=1)
        b = intersectional_audit.bootstrap_gap(df, "y", "p", ["sex"], n_boot=50, min_n=1, seed=1)
        self.assertEqual(a, b)
        self.assertLessEqual(a[0], a[1])

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = intersectional_audit.main(list(args))
        return code, out.getvalue()

    def test_cli_report_and_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            toy_frame().to_csv(path, index=False)
            code, out = self.run_cli(str(path), "--label", "y", "--pred", "p", "--attrs", "sex", "--min-n", "1")
            self.assertEqual(code, 1)
            self.assertIn("Result: FLAGGED", out)
            code, _ = self.run_cli(str(path), "--label", "y", "--pred", "p", "--attrs", "sex",
                                   "--min-n", "1", "--max-gap", "0.9", "--min-ratio", "0.1")
            self.assertEqual(code, 0)

    def test_cli_missing_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            toy_frame().to_csv(path, index=False)
            with redirect_stdout(io.StringIO()), unittest.mock.patch("sys.stderr", io.StringIO()):
                code = intersectional_audit.main([str(path), "--label", "y", "--pred", "p", "--attrs", "age"])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
