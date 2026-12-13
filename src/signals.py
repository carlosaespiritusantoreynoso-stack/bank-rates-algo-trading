"""Step 5 - LATEST SIGNALS: predictions for the last available day (cron job output)."""
import json
from pathlib import Path

import pandas as pd

from . import config as C


def latest_signals(pred_df, best, data_dir=None):
    """Banks to buy today according to the chosen strategy (top-K by probability)."""
    data_dir = Path(data_dir or C.DATA_DIR)
    last = pred_df["Date"].max()
    today = pred_df[pred_df["Date"] == last]
    pc, pr = best["prediction"], best["proba_col"]
    sig = (today[today[pc] == 1].sort_values(pr, ascending=False).head(best.get("k", C.TOP_K)))
    cols = ["Date", "Ticker", pr, "growth_30d", "rsi14", "fedfunds", "dgs10", "curve_10y_1y"]
    sig = sig[cols].rename(columns={pr: "probability"})
    out_dir = data_dir / "signals"
    out_dir.mkdir(parents=True, exist_ok=True)
    sig.to_csv(out_dir / f"signals_{last.date()}.csv", index=False)
    return last, sig


def save_best(best, data_dir=None):
    data_dir = Path(data_dir or C.DATA_DIR)
    (data_dir / "best_strategy.json").write_text(json.dumps(best, indent=2))


def load_best(data_dir=None):
    data_dir = Path(data_dir or C.DATA_DIR)
    return json.loads((data_dir / "best_strategy.json").read_text())
