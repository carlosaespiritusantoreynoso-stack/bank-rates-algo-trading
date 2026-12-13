"""Step 3 - MODELS: Decision Tree, Random Forest, Logistic Regression.

* hyper-parameters are tuned on the VALIDATION period (precision of the positive class);
* the chosen model is re-fitted on TRAIN+VALIDATION;
* custom probability thresholds (decision rules) turn probabilities into 0/1 signals.
"""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from . import config as C

MIN_SIGNALS = 50   # a model that almost never predicts "1" is not useful

GRIDS = {
    "dt": [dict(max_depth=d) for d in (3, 5, 7, 9, 11)],
    "rf": [dict(max_depth=d, n_estimators=100) for d in (6, 10, 14)],
    "lr": [dict(C=c) for c in (0.01, 0.1, 1.0)],
}
THRESHOLDS = {"dt": [0.55, 0.65], "rf": [0.55, 0.60, 0.65], "lr": [0.55, 0.60, 0.65]}


def _make(name, params):
    if name == "dt":
        return DecisionTreeClassifier(random_state=42, **params)
    if name == "rf":
        return RandomForestClassifier(random_state=42, n_jobs=-1, **params)
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, **params))


def _score(y, pred):
    return 0.0 if pred.sum() < MIN_SIGNALS else precision_score(y, pred, zero_division=0)


def fit_models(df, features, target=C.TARGET):
    """Tune on validation, refit on train+validation. Returns (models, grid_report)."""
    tr, va = df[df.split == "train"], df[df.split == "validation"]
    tv = df[df.split.isin(["train", "validation"])]
    models, report = {}, []
    for name, grid in GRIDS.items():
        best, best_s = None, -1
        for p in grid:
            m = _make(name, p).fit(tr[features], tr[target])
            s = _score(va[target], m.predict(va[features]))
            report.append({"model": name, "params": json.dumps(p), "val_precision": round(s, 4)})
            if s > best_s:
                best, best_s = p, s
        final = _make(name, best).fit(tv[features], tv[target])
        models[name] = final
        report.append({"model": name, "params": json.dumps(best) + "  <- chosen",
                       "val_precision": round(best_s, 4)})
        print(f"[model] {name}: best params {best} (val precision {best_s:.3f})")
    return models, pd.DataFrame(report)


def add_predictions(df, models, features):
    """Probabilities for ALL rows + 0/1 signals for several decision rules."""
    df = df.copy()
    for name, m in models.items():
        df[f"proba_{name}"] = m.predict_proba(df[features])[:, 1]
    df["proba_ens"] = (df["proba_rf"] + df["proba_lr"]) / 2
    proba_map = {}
    for name, thrs in THRESHOLDS.items():
        for t in thrs:
            col = f"pred_{name}_{int(round(t * 100))}"
            df[col] = (df[f"proba_{name}"] >= t).astype(int)
            proba_map[col] = f"proba_{name}"
    df["pred_ens_rf_lr_60"] = ((df["proba_rf"] >= .60) & (df["proba_lr"] >= .60)).astype(int)
    proba_map["pred_ens_rf_lr_60"] = "proba_ens"
    # baselines: "buy every bank every day" and simple 30d momentum rule
    df["pred_base_always"] = 1
    df["pred_base_momentum"] = (df["growth_30d"] > 1).astype(int)
    proba_map["pred_base_always"] = "proba_rf"
    proba_map["pred_base_momentum"] = "proba_rf"
    return df, proba_map


def threshold_table(y_true, proba, thresholds=np.arange(0.40, 0.81, 0.02)):
    """Precision / recall / number of signals for each probability threshold."""
    rows = []
    for t in thresholds:
        p = proba >= t
        tp, fp = int((p & (y_true == 1)).sum()), int((p & (y_true == 0)).sum())
        fn = int((~p & (y_true == 1)).sum())
        rows.append({"threshold": round(float(t), 2), "signals": tp + fp,
                     "precision": tp / (tp + fp) if tp + fp else np.nan,
                     "recall": tp / (tp + fn) if tp + fn else np.nan})
    return pd.DataFrame(rows)
