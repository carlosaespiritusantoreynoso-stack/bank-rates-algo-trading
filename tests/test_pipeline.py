"""Smoke tests with synthetic data:  python -m pytest -q   (or python tests/test_pipeline.py)"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["BANKS_DATA_DIR"] = tempfile.mkdtemp()
os.environ["BANKS_REPORT_DIR"] = tempfile.mkdtemp()

import pandas as pd  # noqa: E402

from src import config as C  # noqa: E402
from src import features, pipeline, simulate  # noqa: E402
from src.synthetic import synthetic_macro, synthetic_prices  # noqa: E402


def _dataset():
    return features.build_dataset(synthetic_prices(end="2012-12-31"),
                                  synthetic_macro(end="2012-12-31"))


def test_features_no_nan_and_many_features():
    df = _dataset()
    assert df[C.NUMERICAL].isna().sum().sum() == 0
    assert len(C.NUMERICAL) + len(features.get_dummies_list(df)) >= 20


def test_macro_uses_publication_lag():
    """A monthly value dated on day D must not be visible before D + lag."""
    macro = pd.DataFrame({"series": "UNRATE",
                          "Date": pd.to_datetime(["2020-01-01", "2020-02-01"]),
                          "value": [4.0, 9.0]})
    cal = features._asof_series(
        pd.DataFrame({"Date": pd.to_datetime(["2020-02-05", "2020-02-10"])}),
        macro.assign(unrate=macro["value"]), ["unrate"], 35)
    # 2020-02-01 + 35d = 2020-03-07 -> on Feb 5 / Feb 10 only the January value (4.0) is known
    assert cal["unrate"].tolist() == [4.0, 4.0]


def test_split_is_chronological():
    df = features.temporal_split(_dataset())
    mx = df.groupby("split")["Date"].agg(["min", "max"])
    assert mx.loc["train", "max"] <= mx.loc["validation", "min"]
    assert mx.loc["validation", "max"] <= mx.loc["test", "min"]
    assert (df[df.split == "predict"][C.TARGET].isna()).all()


def test_end_to_end_synthetic():
    pipeline.step_data("synthetic")
    pipeline.step_features()
    pipeline.step_train()
    sim1, sim2, exact, bm, best, curves = pipeline.step_simulate()
    assert len(exact) > 0 and "CAGR" in exact.columns
    pipeline.step_signals()
    assert (Path(C.REPORT_DIR) / "summary.md").exists()


def test_incremental_fills_missing_ticker():
    """A ticker missing from the store (failed download) must get its FULL history later."""
    from src import data
    full = synthetic_prices(end="2010-12-31")
    # PNC stored with only a few recent days (what a failed download used to leave behind)
    stored = pd.concat([full[full.Ticker != "PNC"], full[full.Ticker == "PNC"].tail(9)])
    d = Path(tempfile.mkdtemp())
    stored.to_parquet(d / C.PRICES_FILE)
    synthetic_macro(end="2010-12-31").to_parquet(d / C.MACRO_FILE)
    calls = []

    def fake_prices(tickers, start):
        calls.append((list(tickers), str(start)[:10]))
        return full[full.Ticker.isin(tickers) & (full.Date >= pd.Timestamp(start))]

    orig_p, orig_f = data.download_prices, data.download_fred
    data.download_prices = fake_prices
    data.download_fred = lambda ids: synthetic_macro(end="2010-12-31")
    try:
        prices, _ = data.update_store(d)
    finally:
        data.download_prices, data.download_fred = orig_p, orig_f
    n = prices[prices.Ticker == "PNC"].shape[0]
    assert n == full[full.Ticker == "PNC"].shape[0], n
    assert calls[0][0] == ["PNC"] and calls[0][1] == C.START_DATE


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
