"""Step 2 - TRANSFORMATIONS: one unified table + 30+ features + dummies + target.

Leakage rules
* every feature of day t uses only information available at the close of day t;
* macro series are shifted by their publication lag (see config.FRED_SERIES);
* the target (growth over the NEXT 30 trading days) is never used as a feature.
"""
import numpy as np
import pandas as pd

from . import config as C


def _dt(s):
    """tz-naive datetime64[ns] (pandas 2 and 3 may default to different units)."""
    s = pd.to_datetime(s)
    if getattr(s.dt, "tz", None) is not None:
        s = s.dt.tz_localize(None)
    return s.astype("datetime64[ns]")


def _rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _ticker_features(g):
    """Features and targets for ONE bank (rows sorted by date)."""
    g = g.sort_values("Date").copy()
    c, h = g["Close"], C.HORIZON
    for n in (1, 5, 10, 30, 90):
        g[f"growth_{n}d"] = c / c.shift(n)
    for n in (10, 20, 50, 200):
        g[f"sma{n}_ratio"] = c / c.rolling(n).mean()
    r = c.pct_change()
    g["vol_20d"] = r.rolling(20).std() * np.sqrt(252)
    g["vol_60d"] = r.rolling(60).std() * np.sqrt(252)
    g["rsi14"] = _rsi(c)
    hi, lo = c.rolling(252, min_periods=252).max(), c.rolling(252, min_periods=252).min()
    g["range_pos_252"] = (c - lo) / (hi - lo)
    g["drawdown_252"] = c / hi - 1
    lv = np.log1p(g["Volume"])
    g["volume_z60"] = (lv - lv.rolling(60).mean()) / lv.rolling(60).std()
    g["gap_open"] = g["Open"] / c.shift(1) - 1
    g["hl_range"] = (g["High"] - g["Low"]) / c
    # ---- targets (look into the future: NEVER features)
    g[C.TARGET_RET] = c.shift(-h) / c
    fut_min = c.iloc[::-1].rolling(h).min().iloc[::-1].shift(-1)   # min of t+1..t+h
    g[C.TARGET_MIN] = fut_min / c
    return g


def _market_context(prices):
    b = prices[prices["Ticker"].isin(C.BENCH)].pivot(index="Date", columns="Ticker",
                                                     values="Close")
    m = pd.DataFrame(index=b.index)
    m["spx_growth_30d"] = b["^GSPC"] / b["^GSPC"].shift(30)
    m["kbe_growth_30d"] = b["KBE"] / b["KBE"].shift(30)
    m["xlf_growth_30d"] = b["XLF"] / b["XLF"].shift(30)
    m["spx_vol_20d"] = b["^GSPC"].pct_change().rolling(20).std() * np.sqrt(252)
    # regime: volatility above its own expanding median (no look-ahead)
    med = m["spx_vol_20d"].expanding(min_periods=252).median()
    m["reg_high_vol"] = (m["spx_vol_20d"] > med).astype("int32")
    return m.reset_index()


def _asof_series(cal, s, cols, lag_days):
    """Attach series columns to the calendar using only values already published."""
    s = s.dropna(subset=[cols[0]]).copy()
    s["avail"] = _dt(s["Date"]) + pd.Timedelta(days=lag_days)
    s = s.sort_values("avail")[["avail"] + cols]
    cal = cal.copy()
    cal["Date"] = _dt(cal["Date"])          # same dtype on both sides of merge_asof
    out = pd.merge_asof(cal.sort_values("Date"), s, left_on="Date", right_on="avail",
                        direction="backward")
    return out.drop(columns="avail")


def _macro_daily(macro, dates):
    cal = pd.DataFrame({"Date": _dt(pd.Series(sorted(set(dates))))})
    m = {k: v.sort_values("Date").reset_index(drop=True) for k, v in macro.groupby("series")}
    ff = m["FEDFUNDS"].assign(fedfunds=lambda d: d["value"])
    ff["fedfunds_chg_3m"] = ff["fedfunds"] - ff["fedfunds"].shift(3)
    cpi = m["CPILFESL"].assign(cpi_yoy=lambda d: d["value"].pct_change(12))
    ur = m["UNRATE"].assign(unrate=lambda d: d["value"])
    ur["unrate_chg_6m"] = ur["unrate"] - ur["unrate"].shift(6)
    d1 = m["DGS1"].assign(dgs1=lambda d: d["value"])
    d10 = m["DGS10"].assign(dgs10=lambda d: d["value"])
    cal = _asof_series(cal, ff, ["fedfunds", "fedfunds_chg_3m"], C.FRED_SERIES["FEDFUNDS"])
    cal = _asof_series(cal, cpi, ["cpi_yoy"], C.FRED_SERIES["CPILFESL"])
    cal = _asof_series(cal, ur, ["unrate", "unrate_chg_6m"], C.FRED_SERIES["UNRATE"])
    cal = _asof_series(cal, d1, ["dgs1"], C.FRED_SERIES["DGS1"])
    cal = _asof_series(cal, d10, ["dgs10"], C.FRED_SERIES["DGS10"])
    cal["curve_10y_1y"] = cal["dgs10"] - cal["dgs1"]
    cal["dgs10_chg_30d"] = cal["dgs10"] - cal["dgs10"].shift(30)
    # interest-rate regimes (dummies)
    cal["reg_hiking"] = (cal["fedfunds_chg_3m"] > 0.25).astype("int32")
    cal["reg_cutting"] = (cal["fedfunds_chg_3m"] < -0.25).astype("int32")
    cal["reg_curve_inverted"] = (cal["curve_10y_1y"] < 0).astype("int32")
    return cal


def build_dataset(prices, macro):
    """Combine everything into ONE dataframe (one row per bank and day)."""
    prices = prices.copy()
    prices["Date"] = _dt(prices["Date"])
    macro = macro.copy()
    macro["Date"] = _dt(macro["Date"])

    banks = prices[prices["Ticker"].isin(C.BANKS)]
    df = pd.concat([_ticker_features(g) for _, g in banks.groupby("Ticker")],
                   ignore_index=True)

    mkt = _market_context(prices)
    df = df.merge(mkt, on="Date", how="left")
    df["rel_kbe_30d"] = df["growth_30d"] - df["kbe_growth_30d"]
    df["rel_spx_30d"] = df["growth_30d"] - df["spx_growth_30d"]

    mac = _macro_daily(macro, df["Date"].unique())
    df = df.merge(mac, on="Date", how="left")

    # categorical -> dummies
    df["Month"] = df["Date"].dt.month_name()
    df["Weekday"] = df["Date"].dt.day_name()
    dummies = pd.get_dummies(df[["Month", "Weekday", "Ticker"]], dtype="int32")
    df = pd.concat([df, dummies], axis=1)

    # target: 1 if the bank grows in the next 30 trading days (NaN when unknown)
    df[C.TARGET] = np.where(df[C.TARGET_RET].isna(), np.nan,
                            (df[C.TARGET_RET] > 1).astype(float))

    df = df.dropna(subset=C.NUMERICAL).sort_values(["Date", "Ticker"]).reset_index(drop=True)
    return df


def get_dummies_list(df):
    """Names of all dummy columns (month, weekday, ticker, regimes)."""
    return [c for c in df.columns
            if c.startswith(("Month_", "Weekday_", "Ticker_", "reg_"))]


def get_feature_sets(df):
    num, dum = list(C.NUMERICAL), get_dummies_list(df)
    return {"NUMERICAL": num, "DUMMIES": dum, "FEATURES": num + dum,
            "TO_PREDICT": [C.TARGET_RET, C.TARGET]}


def temporal_split(df, train_prop=C.TRAIN_PROP, val_prop=C.VAL_PROP):
    """Chronological split (no shuffling!). Rows with unknown target -> 'predict'."""
    df = df.copy()
    lab = df[df[C.TARGET].notna()]
    d0, d1 = lab["Date"].min(), lab["Date"].max()
    span = (d1 - d0).days
    t_end = d0 + pd.Timedelta(days=span * train_prop)
    v_end = t_end + pd.Timedelta(days=span * val_prop)
    df["split"] = "predict"
    known = df[C.TARGET].notna()
    df.loc[known & (df["Date"] <= t_end), "split"] = "train"
    df.loc[known & (df["Date"] > t_end) & (df["Date"] <= v_end), "split"] = "validation"
    df.loc[known & (df["Date"] > v_end), "split"] = "test"
    return df
