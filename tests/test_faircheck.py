import io
import json
import math
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import faircheck  # noqa: E402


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
        r = faircheck.rates([1, 1, 0, 0], [1, 0, 1, 0])
        self.assertEqual(r["n"], 4)
        self.assertEqual(r["positives"], 2)
        self.assertAlmostEqual(r["error_rate"], 0.5)
        self.assertAlmostEqual(r["tpr"], 0.5)
        self.assertAlmostEqual(r["fpr"], 0.5)
        self.assertAlmostEqual(r["selection_rate"], 0.5)

    def test_undefined_rates_are_nan(self):
        r = faircheck.rates([0, 0], [0, 1])
        self.assertTrue(math.isnan(r["tpr"]))
        self.assertAlmostEqual(r["fpr"], 0.5)

    def test_matches_sklearn_confusion_matrix(self):
        from sklearn.metrics import confusion_matrix
        y = [1, 0, 1, 1, 0, 0, 1, 0, 1, 0]
        p = [1, 1, 0, 1, 0, 0, 1, 1, 0, 0]
        tn, fp, fn, tp = confusion_matrix(y, p).ravel()
        r = faircheck.rates(y, p)
        self.assertAlmostEqual(r["tpr"], tp / (tp + fn))
        self.assertAlmostEqual(r["fpr"], fp / (fp + tn))
        self.assertAlmostEqual(r["error_rate"], (fp + fn) / len(y))


class GroupTableTests(unittest.TestCase):
    def test_contains_overall_single_and_intersectional_groups(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=1)
        self.assertEqual(list(table["level"].unique()), ["overall", "sex", "race", "sex x race"])
        self.assertEqual(len(table), 1 + 2 + 2 + 4)
        self.assertIn("sex=B & race=X", set(table["group"]))

    def test_group_values(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1).set_index("group")
        self.assertAlmostEqual(table.loc["sex=A", "error_rate"], 0.25)
        self.assertAlmostEqual(table.loc["sex=B", "error_rate"], 0.5)

    def test_small_groups_are_marked(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=3)
        self.assertTrue(table.loc[table["level"] == "sex x race", "small"].all())
        self.assertFalse(table.loc[table["level"] == "sex", "small"].any())


class DisparityTests(unittest.TestCase):
    def test_gap_and_flag(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        gaps = faircheck.disparities(table, max_gap=0.2).set_index("metric")
        self.assertAlmostEqual(gaps.loc["error_rate", "value"], 0.25)
        self.assertEqual(gaps.loc["error_rate", "worst_group"], "sex=B")
        self.assertTrue(gaps.loc["error_rate", "flag"])
        self.assertFalse(faircheck.disparities(table, max_gap=0.3).set_index("metric").loc["error_rate", "flag"])

    def test_selection_rate_ratio(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        row = faircheck.disparities(table).set_index("metric").loc["selection_rate"]
        self.assertEqual(row["kind"], "ratio")
        self.assertAlmostEqual(row["value"], 0.25 / 0.5)
        self.assertTrue(row["flag"])

    def test_small_groups_are_excluded(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex", "race"], min_n=3)
        gaps = faircheck.disparities(table)
        self.assertNotIn("sex x race", set(gaps["level"]))

    def test_no_gap_when_groups_identical(self):
        df = pd.concat([toy_frame().assign(sex="A"), toy_frame().assign(sex="B")])
        table = faircheck.group_table(df, "y", "p", ["sex"], min_n=1)
        self.assertFalse(faircheck.disparities(table)["flag"].any())

    def test_tpr_and_fpr_need_enough_positives_and_negatives(self):
        # Each sex group has 2 positives and 2 negatives.
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        strict = set(faircheck.disparities(table, min_count=3)["metric"])
        self.assertEqual(strict, {"error_rate", "selection_rate"})
        loose = faircheck.disparities(table, min_count=2).set_index("metric")
        self.assertIn("tpr", loose.index)
        self.assertEqual(loose.loc["tpr", "groups_compared"], 2)

    def test_negatives_are_counted(self):
        r = faircheck.rates([1, 0, 0, 0], [1, 1, 0, 0])
        self.assertEqual((r["positives"], r["negatives"]), (1, 3))


class BootstrapAndCliTests(unittest.TestCase):
    def test_bootstrap_interval_is_ordered_and_reproducible(self):
        df = pd.concat([toy_frame()] * 20, ignore_index=True)
        a = faircheck.bootstrap_interval(df, "y", "p", ["sex"], n_boot=50, min_n=1, seed=1)
        b = faircheck.bootstrap_interval(df, "y", "p", ["sex"], n_boot=50, min_n=1, seed=1)
        self.assertEqual(a, b)
        self.assertLessEqual(a[0], a[1])

    def test_intervals_mark_uncertain_checks(self):
        df = pd.concat([toy_frame()] * 20, ignore_index=True)
        table = faircheck.group_table(df, "y", "p", ["sex"], min_n=1)
        gaps = faircheck.disparities(table, min_count=2)
        with_ci = faircheck.add_intervals(df, "y", "p", gaps, max_gap=0.25, min_n=1,
                                                     min_count=2, n_boot=100, seed=0)
        self.assertTrue({"ci_low", "ci_high", "uncertain"} <= set(with_ci.columns))
        self.assertTrue((with_ci["ci_low"] <= with_ci["ci_high"]).all())
        by_metric = with_ci.set_index("metric")
        # The error-rate gap is exactly at the threshold, so its interval contains it.
        self.assertTrue(by_metric.loc["error_rate", "uncertain"])
        # The FPR gap (0.5) is far above the threshold, so it is not uncertain.
        self.assertFalse(by_metric.loc["fpr", "uncertain"])
        # The TPR gap is 0, but the interval of a largest absolute gap lies above 0:
        # the bootstrap of a max-min statistic is biased upwards.
        self.assertEqual(by_metric.loc["tpr", "value"], 0)
        self.assertGreater(by_metric.loc["tpr", "ci_low"], 0)

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = faircheck.main(list(args))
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

    def test_cli_bootstrap_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            pd.concat([toy_frame()] * 10).to_csv(path, index=False)
            code, out = self.run_cli(str(path), "--label", "y", "--pred", "p", "--attrs", "sex",
                                     "--min-n", "1", "--bootstrap", "20", "--seed", "3")
            self.assertEqual(code, 1)
            self.assertIn("ci_low", out)
            self.assertIn("bootstrap=20, seed=3", out)

    def test_cli_missing_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            toy_frame().to_csv(path, index=False)
            with redirect_stdout(io.StringIO()), unittest.mock.patch("sys.stderr", io.StringIO()):
                code = faircheck.main([str(path), "--label", "y", "--pred", "p", "--attrs", "age"])
            self.assertEqual(code, 2)


class ValidationTests(unittest.TestCase):
    def test_valid_input_has_no_problems(self):
        self.assertEqual(faircheck.validate_input(toy_frame(), "y", "p", ["sex", "race"]), [])

    def test_float_zero_one_is_accepted(self):
        df = toy_frame().astype({"y": float, "p": float})
        self.assertEqual(faircheck.validate_input(df, "y", "p", ["sex"]), [])

    def test_non_binary_values_are_rejected(self):
        df = toy_frame()
        df.loc[0, "p"] = 2
        problems = faircheck.validate_input(df, "y", "p", ["sex"])
        self.assertEqual(len(problems), 1)
        self.assertIn("'p' must contain only 0 and 1", problems[0])

    def test_text_labels_are_rejected(self):
        df = toy_frame().assign(y=lambda d: d["y"].map({1: "yes", 0: "no"}))
        self.assertIn("'y' must contain only 0 and 1", faircheck.validate_input(df, "y", "p", ["sex"])[0])

    def test_missing_labels_are_rejected(self):
        df = toy_frame().astype({"y": float})
        df.loc[[0, 1], "y"] = float("nan")
        self.assertIn("2 missing values", faircheck.validate_input(df, "y", "p", ["sex"])[0])

    def test_empty_input_is_rejected(self):
        self.assertEqual(faircheck.validate_input(toy_frame().iloc[:0], "y", "p", ["sex"]),
                         ["the input has no rows"])

    def test_cli_rejects_non_binary_predictions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            toy_frame().assign(p=lambda d: d["p"] * 3).to_csv(path, index=False)
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), unittest.mock.patch("sys.stderr", err):
                code = faircheck.main([str(path), "--label", "y", "--pred", "p", "--attrs", "sex"])
            self.assertEqual(code, 2)
            self.assertIn("must contain only 0 and 1", err.getvalue())


class MissingAttributeTests(unittest.TestCase):
    def frame_with_gap(self):
        df = toy_frame()
        df.loc[[0, 5], "race"] = None
        return df

    def test_counts_only_attributes_with_missing_values(self):
        self.assertEqual(faircheck.missing_attribute_counts(self.frame_with_gap(), ["sex", "race"]),
                         {"race": 2})
        self.assertEqual(faircheck.missing_attribute_counts(toy_frame(), ["sex", "race"]), {})

    def test_missing_rows_are_left_out_of_groups_but_not_overall(self):
        table = faircheck.group_table(self.frame_with_gap(), "y", "p", ["race"], min_n=1)
        self.assertEqual(table.loc[table["level"] == "overall", "n"].item(), 8)
        self.assertEqual(table.loc[table["level"] == "race", "n"].sum(), 6)

    def test_report_mentions_missing_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pred.csv"
            self.frame_with_gap().to_csv(path, index=False)
            with redirect_stdout(io.StringIO()) as out:
                faircheck.main([str(path), "--label", "y", "--pred", "p", "--attrs", "sex", "race",
                                "--min-n", "1"])
            self.assertIn("## Rows with missing attribute values", out.getvalue())
            self.assertIn("race: 2 rows", out.getvalue())

    def test_report_has_no_missing_section_for_complete_data(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        report = faircheck.build_report(table, faircheck.disparities(table), {})
        self.assertNotIn("missing attribute values", report)


class JsonOutputTests(unittest.TestCase):
    def test_summary_matches_disparities(self):
        table = faircheck.group_table(toy_frame(), "y", "p", ["sex"], min_n=1)
        gaps = faircheck.disparities(table, max_gap=0.2)
        summary = faircheck.json_summary(table, gaps, {"max_gap": 0.2})
        self.assertEqual(summary["result"], "FLAGGED")
        self.assertEqual(summary["checks_total"], len(gaps))
        self.assertEqual(summary["checks_flagged"], int(gaps["flag"].sum()))
        error = next(c for c in summary["checks"] if c["metric"] == "error_rate")
        self.assertAlmostEqual(error["value"], 0.25)
        self.assertIs(error["flag"], True)

    def test_cli_writes_strict_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, json_path = Path(tmp) / "pred.csv", Path(tmp) / "report.json"
            df = toy_frame()
            df.loc[0, "race"] = None
            df.to_csv(csv_path, index=False)
            with redirect_stdout(io.StringIO()):
                code = faircheck.main([str(csv_path), "--label", "y", "--pred", "p", "--attrs", "sex", "race",
                                       "--min-n", "2", "--json", str(json_path)])
            text = json_path.read_text(encoding="utf-8")
            self.assertNotIn("NaN", text)
            data = json.loads(text)
            self.assertEqual(code, 1 if data["result"] == "FLAGGED" else 0)
            self.assertEqual(data["settings"]["min_n"], 2)
            self.assertEqual(data["missing_attribute_rows"], {"race": 1})
            self.assertTrue(all(g["n"] < 2 for g in data["small_groups"]))


if __name__ == "__main__":
    unittest.main()
