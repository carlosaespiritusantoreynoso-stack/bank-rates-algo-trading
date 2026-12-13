"""Synthetic data generator.

Only used for automated tests and for a quick smoke test of the pipeline when the
internet is not available (`python run_pipeline.py --mode synthetic`).
It is NOT used for any result reported in the README.
"""
import numpy as np
import pandas as pd
from .config import BANKS, BENCH


def synthetic_prices(start="2005-01-03", end="2026-06-30", seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    frames = []
    common = rng.normal(0.0003, 0.010, len(dates))      # shared market factor
    for t in BANKS + BENCH:
        r = common + rng.normal(0, 0.008, len(dates))
        close = 50 * np.exp(np.cumsum(r))
        df = pd.DataFrame({
            "Date": dates,
            "Open": close * (1 + rng.normal(0, 0.003, len(dates))),
            "High": close * 1.01, "Low": close * 0.99, "Close": close,
            "Volume": rng.integers(1_000_000, 5_000_000, len(dates)),
            "Ticker": t})
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def synthetic_macro(start="2004-01-01", end="2026-06-30", seed=1):
    rng = np.random.default_rng(seed)
    bd = pd.bdate_range(start, end)
    md = pd.date_range(start, end, freq="MS")
    out = []
    ff = np.clip(2 + np.cumsum(rng.normal(0, 0.15, len(md))), 0.05, 6)
    out.append(pd.DataFrame({"series": "FEDFUNDS", "Date": md, "value": ff}))
    d10 = np.clip(3 + np.cumsum(rng.normal(0, 0.03, len(bd))), 0.5, 6)
    out.append(pd.DataFrame({"series": "DGS10", "Date": bd, "value": d10}))
    d1 = np.clip(d10 - 0.5 + rng.normal(0, 0.1, len(bd)), 0.05, 6)
    out.append(pd.DataFrame({"series": "DGS1", "Date": bd, "value": d1}))
    cpi = 200 * np.cumprod(1 + rng.normal(0.002, 0.001, len(md)))
    out.append(pd.DataFrame({"series": "CPILFESL", "Date": md, "value": cpi}))
    ur = np.clip(5 + np.cumsum(rng.normal(0, 0.1, len(md))), 3, 10)
    out.append(pd.DataFrame({"series": "UNRATE", "Date": md, "value": ur}))
    return pd.concat(out, ignore_index=True)
