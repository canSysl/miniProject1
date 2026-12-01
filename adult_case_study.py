"""Case study: audit two simple income classifiers trained on the UCI Adult dataset.

Downloads Adult (OpenML id "adult", version 2, CC BY 4.0), trains a logistic
regression and a decision tree, saves test-set predictions, and runs the
intersectional audit on sex, race and their intersection.

Usage:
    python adult_case_study.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.datasets import fetch_openml
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

import intersectional_audit

SEED = 42
OUT = Path("results")
ATTRS = ["sex", "race"]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    data = fetch_openml("adult", version=2, as_frame=True, data_home="data").frame.dropna()
    y = (data["class"] == ">50K").astype(int)
    X = data.drop(columns=["class", "fnlwgt"])
    categorical = X.select_dtypes(exclude="number").columns.tolist()
    numeric = X.select_dtypes(include="number").columns.tolist()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)

    def pipeline(model):
        prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
                                  ("num", StandardScaler(), numeric)])
        return make_pipeline(prep, model)

    models = {
        "logreg": pipeline(LogisticRegression(max_iter=2000)),
        "tree": pipeline(DecisionTreeClassifier(max_depth=8, random_state=SEED)),
    }
    print(f"rows after dropping missing values: {len(data)}; test rows: {len(X_test)}")

    for name, model in models.items():
        model.fit(X_train, y_train)
        frame = X_test[ATTRS].astype(str).assign(y_true=y_test.values, y_pred=model.predict(X_test))
        frame.to_csv(OUT / f"adult_{name}_predictions.csv", index=False)

        table = intersectional_audit.group_table(frame, "y_true", "y_pred", ATTRS, min_n=30)
        gaps = intersectional_audit.disparities(table, max_gap=0.05, min_ratio=0.8)
        report = intersectional_audit.build_report(table, gaps, {"model": name, "min_n": 30, "max_gap": 0.05, "min_ratio": 0.8})
        (OUT / f"adult_{name}_report.md").write_text(report, encoding="utf-8")
        table.to_csv(OUT / f"adult_{name}_groups.csv", index=False)
        gaps.to_csv(OUT / f"adult_{name}_gaps.csv", index=False)

        overall = table.iloc[0]
        print(f"\n== {name}: overall error {overall['error_rate']:.3f}, "
              f"{int(gaps['flag'].sum())} of {len(gaps)} checks flagged")
        print(gaps.to_string(index=False))
        for attrs in (["sex"], ["race"], ["sex", "race"]):
            low, high = intersectional_audit.bootstrap_gap(frame, "y_true", "y_pred", attrs, "error_rate", n_boot=300, seed=SEED)
            print(f"bootstrap 95% CI of error-rate gap for {' x '.join(attrs)}: [{low:.3f}, {high:.3f}]")

        if name == "logreg":
            inter = table[table["level"] == "sex x race"].sort_values("error_rate")
            fig, ax = plt.subplots(figsize=(7, 3.6))
            colors = ["#999999" if s else "#3b6ea8" for s in inter["small"]]
            ax.barh(inter["group"].str.replace("sex=", "").str.replace(" & race=", ", "), inter["error_rate"], color=colors)
            ax.axvline(overall["error_rate"], color="black", linestyle="--", linewidth=1, label="overall")
            ax.set_xlabel("error rate (grey: n < 30, not compared)")
            ax.legend(loc="lower right")
            fig.tight_layout()
            fig.savefig(OUT / "adult_logreg_intersectional_error.png", dpi=200)
            print(inter[["group", "n", "error_rate", "tpr", "fpr", "selection_rate", "small"]].to_string(index=False))


if __name__ == "__main__":
    main()
