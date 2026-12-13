"""Exploratory analysis and error analysis."""
import numpy as np
import pandas as pd

from . import config as C


def target_summary(df):
    g = df[C.TARGET_RET].dropna()
    return {"rows": int(len(df)), "labelled_rows": int(len(g)),
            "share_positive": float((g > 1).mean()),
            "median_growth_30d": float(g.median()),
            "q25": float(g.quantile(.25)), "q75": float(g.quantile(.75))}


def correlations(df, features, top=15):
    """Correlation of every feature with the binary target (absolute value sorted)."""
    lab = df[df[C.TARGET].notna()]
    c = lab[features + [C.TARGET]].corr()[C.TARGET].drop(C.TARGET)
    out = pd.DataFrame({"corr": c, "abs_corr": c.abs()}).sort_values("abs_corr", ascending=False)
    return out.head(top)


def precision_by(test, pred_col, group_col):
    """Where does a decision rule work (or fail)? precision and signals by group."""
    sel = test[test[pred_col] == 1]
    if sel.empty:
        return pd.DataFrame()
    g = sel.groupby(group_col).agg(signals=(C.TARGET, "size"),
                                   precision=(C.TARGET, "mean"),
                                   avg_ret_30d=(C.TARGET_RET, lambda s: s.mean() - 1))
    return g.sort_values("precision", ascending=False)
