"""Pipeline steps. Each step reads/writes files in DATA_DIR (outside GitHub),
so every step can be run alone, from a notebook, from the CLI or from cron.
"""
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from . import config as C
from . import analysis, data, features, model, notify, signals, simulate
from .report import df_md


def _dir(p):
    p = Path(p)
    p.mkdir(parents=True, exist_ok=True)
    return p


# ------------------------------------------------------------------ 1 data
def step_data(mode="download"):
    if mode == "synthetic":
        from .synthetic import synthetic_macro, synthetic_prices
        d = _dir(C.DATA_DIR)
        synthetic_prices().to_parquet(d / C.PRICES_FILE)
        synthetic_macro().to_parquet(d / C.MACRO_FILE)
        print("[data] synthetic data written (smoke test only)")
        return
    data.update_store()


# ------------------------------------------------------------- 2 transform
def step_features():
    prices, macro = data.load_store()
    df = features.build_dataset(prices, macro)
    df.to_parquet(_dir(C.DATA_DIR) / C.DATASET_FILE)
    fs = features.get_feature_sets(df)
    print(f"[features] dataset {df.shape}; {len(fs['NUMERICAL'])} numeric + "
          f"{len(fs['DUMMIES'])} dummies; last day {df['Date'].max().date()}")
    return df


# ---------------------------------------------------------------- 3 models
def step_train(dataset_file=None, drive_id=None):
    if dataset_file or drive_id:
        df = data.load_prebuilt_dataset(dataset_file, drive_id)      # regime: file
    else:
        df = pd.read_parquet(C.DATA_DIR / C.DATASET_FILE)
    fs = features.get_feature_sets(df)
    df = features.temporal_split(df)
    print(df["split"].value_counts().to_dict())
    models, grid = model.fit_models(df, fs["FEATURES"])
    pred_df, proba_map = model.add_predictions(df, models, fs["FEATURES"])
    d = _dir(C.DATA_DIR)
    pred_df.to_parquet(d / C.PREDICTIONS_FILE)
    joblib.dump({"models": models, "features": fs["FEATURES"], "proba_map": proba_map},
                d / "models.joblib")
    _dir(C.REPORT_DIR)
    grid.to_csv(Path(C.REPORT_DIR) / "hyperparameter_search.csv", index=False)
    return pred_df, proba_map, grid


# ------------------------------------------------------------ 4 simulation
def step_simulate():
    d = Path(C.DATA_DIR)
    pred_df = pd.read_parquet(d / C.PREDICTIONS_FILE)
    proba_map = joblib.load(d / "models.joblib")["proba_map"]
    fs = features.get_feature_sets(pred_df)
    test = pred_df[pred_df["split"] == "test"].copy()
    pred_cols = list(proba_map)
    model_cols = [c for c in pred_cols if not c.startswith("pred_base")]

    sim1 = simulate.vector_sim(test, pred_cols, label="sim1_all_signals")
    sim2 = simulate.vector_sim(test, pred_cols, proba_map, top_k=C.TOP_K,
                               label=f"sim2_top{C.TOP_K}_per_day")

    exact_rows, curves = [], {}
    for pc in pred_cols:
        res, eq = simulate.exact_sim(test, pc, proba_map[pc])
        exact_rows.append(res)
        curves[pc] = eq
    exact = pd.DataFrame(exact_rows)
    start, end = test["Date"].min(), test["Date"].max()
    prices = pd.read_parquet(d / C.PRICES_FILE)
    prices["Date"] = pd.to_datetime(prices["Date"]).astype("datetime64[ns]")
    bm = pd.DataFrame(simulate.benchmark_metrics(prices, C.BENCH, start, end)).T.reset_index()
    bm = bm.rename(columns={"index": "benchmark"})

    # choose the strategy to trade live (needs enough trades; selected on TEST -> optimistic)
    cand = exact[exact["prediction"].isin(model_cols) & (exact["trades"] >= 50)]
    best_row = cand.sort_values("CAGR", ascending=False).iloc[0] if len(cand) else exact.iloc[0]
    best = {"prediction": best_row["prediction"], "proba_col": proba_map[best_row["prediction"]],
            "k": C.TOP_K, "exact_CAGR_test": float(best_row["CAGR"])}
    signals.save_best(best)

    # --------------- exploratory / error analysis
    tgt = analysis.target_summary(pred_df)
    corr = analysis.correlations(pred_df, fs["NUMERICAL"])
    by_ticker = analysis.precision_by(test, best["prediction"], "Ticker")
    test["Month"] = test["Date"].dt.month_name()
    by_month = analysis.precision_by(test, best["prediction"], "Month")

    R = _dir(C.REPORT_DIR)
    sim1.to_csv(R / "sim1_vector_results.csv", index=False)
    sim2.to_csv(R / "sim2_topk_results.csv", index=False)
    exact.to_csv(R / "exact_simulation_results.csv", index=False)
    md = [f"# Results summary (generated {datetime.now():%Y-%m-%d %H:%M})",
          f"Test period: {start.date()} -> {end.date()} | {len(test)} test rows",
          "\n## Target", df_md(pd.DataFrame([tgt])),
          "\n## Top correlations with the target", df_md(corr, index=True),
          "\n## Vector simulation sim1 (every signal, $100, 0.2% fees)",
          df_md(sim1.sort_values("CAGR", ascending=False)),
          f"\n## Vector simulation sim2 (top {C.TOP_K} per day)",
          df_md(sim2.sort_values("CAGR", ascending=False)),
          "\n## Exact simulation (reinvestment, stop-loss "
          f"{int(C.STOP_LOSS*100)}%, max {C.TOP_K} new positions/day)",
          df_md(exact.sort_values("CAGR", ascending=False)),
          "\n## Benchmarks (buy & hold, same period)", df_md(bm),
          f"\n## Chosen strategy: `{best['prediction']}`",
          "\nPrecision by bank:", df_md(by_ticker, index=True),
          "\nPrecision by month:", df_md(by_month, index=True),
          "\n> CAGR columns are growth factors (1.10 = +10% per year). Strategy choice was "
          "made on the test period, so results are optimistic; the real test is the "
          "forward (live) use of the signals. Sharpe/drawdown of the exact simulation are "
          "computed on REALISED equity (it only moves when a position closes), so they are "
          "smoother than a mark-to-market curve and NOT directly comparable with the "
          "buy-and-hold benchmarks; compare CAGR first."]
    (R / "summary.md").write_text("\n".join(md))
    print(f"[simulate] best strategy {best}; report in {R/'summary.md'}")
    return sim1, sim2, exact, bm, best, curves


# --------------------------------------------------------------- 5 signals
def step_signals(notify_telegram=False, place_orders=False, dry_run=True):
    d = Path(C.DATA_DIR)
    pred_df = pd.read_parquet(d / C.PREDICTIONS_FILE)
    best = signals.load_best()
    last, sig = signals.latest_signals(pred_df, best)
    text = (f"Bank signals for {last.date()} (strategy {best['prediction']}):\n"
            + (sig[["Ticker", "probability"]].to_string(index=False) if len(sig)
               else "no signal today"))
    print(text)
    if notify_telegram:
        notify.send_telegram(text)
    if place_orders and len(sig):
        from . import broker
        broker.place_orders(sig, dry_run=dry_run)
    return last, sig
