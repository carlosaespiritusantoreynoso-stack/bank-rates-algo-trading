"""Step 1 - DATA: download prices (yfinance) and macro series (FRED), incrementally.

Incremental loading: the local store (parquet in DATA_DIR, outside GitHub) is read,
only the missing recent days are requested from the sources and merged.
"""
import io
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from . import config as C

PRICE_FIELDS = ["Open", "High", "Low", "Close", "Volume"]
MIN_STORED_ROWS = 1000     # ~4 years of daily data; fewer rows = incomplete history


def _dt(s):
    """Normalise to tz-naive datetime64[ns] (avoids merge_asof dtype problems)."""
    return pd.to_datetime(s).dt.tz_localize(None).astype("datetime64[ns]")


# ---------------------------------------------------------------- prices
def _extract(raw, t):
    """OHLCV of ticker t from a yfinance frame (MultiIndex or flat); None if no data."""
    cols = raw.columns
    try:
        if isinstance(cols, pd.MultiIndex):
            sub = pd.DataFrame({f: raw[f][t] for f in PRICE_FIELDS})
        else:
            sub = pd.DataFrame({f: raw[f] for f in PRICE_FIELDS})
    except KeyError:
        return None
    sub = sub.dropna(subset=["Close"])
    if sub.empty:
        return None
    sub.index.name = "Date"
    sub = sub.reset_index()
    sub["Ticker"] = t
    return sub


def download_prices(tickers, start, retries=3):
    """Daily adjusted OHLCV in long format: Date, Open..Volume, Ticker.

    One batch request first; tickers that fail (yfinance sometimes returns errors such as
    'database is locked') are retried one by one."""
    import time
    import yfinance as yf
    tickers = list(tickers)
    raw = yf.download(tickers, start=str(start)[:10], auto_adjust=True,
                      progress=False, group_by="column")
    got = {}
    for t in tickers:
        sub = _extract(raw, t)
        if sub is not None:
            got[t] = sub
    for t in [t for t in tickers if t not in got]:
        for i in range(retries):
            print(f"[data] retrying {t} ({i + 1}/{retries})")
            time.sleep(3 * (i + 1))
            one = yf.download(t, start=str(start)[:10], auto_adjust=True,
                              progress=False, threads=False)
            sub = _extract(one, t)
            if sub is not None:
                got[t] = sub
                break
    missing = [t for t in tickers if t not in got]
    if missing:
        print(f"[data] WARNING: no data for {missing}")
    out = pd.concat(list(got.values()), ignore_index=True)
    out["Date"] = _dt(out["Date"])
    return out


# ----------------------------------------------------------------- macro
def _fred_csv(sid, tries=None):
    """One FRED series as a dataframe. Retries with growing waits: the FRED CSV endpoint
    is sometimes slow from cloud notebooks (read timeouts). If env var FRED_API_KEY is set,
    the official JSON API is used instead (free key: https://fredaccount.stlouisfed.org)."""
    import os
    import time
    key = os.environ.get("FRED_API_KEY")
    tries = tries or (5 if key else 3)
    if key:
        url = ("https://api.stlouisfed.org/fred/series/observations?series_id="
               f"{sid}&api_key={key}&file_type=json")
    else:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2003-01-01"
    last = None
    for i in range(tries):
        try:
            resp = requests.get(url, timeout=(15, 60 if key else 45),
                                headers={"User-Agent": "Mozilla/5.0 bank-rates-algo-trading"})
            resp.raise_for_status()
            if key:
                obs = resp.json()["observations"]
                df = pd.DataFrame(obs)[["date", "value"]]
            else:
                df = pd.read_csv(io.StringIO(resp.text))
            df.columns = ["Date", "value"]
            return df
        except Exception as e:                      # timeout, 5xx, bad payload ...
            last = e
            wait = 5 * (i + 1)
            print(f"[data] FRED {sid} attempt {i + 1}/{tries} failed "
                  f"({type(e).__name__}); retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError(
        f"FRED download failed for {sid}: {last}\n"
        "The FRED website is not answering from this machine. Fix: create a free API key "
        "(https://fredaccount.stlouisfed.org -> API Keys) and run, before the pipeline:\n"
        "    import os; os.environ['FRED_API_KEY'] = 'YOUR_KEY'")


def download_fred(series_ids):
    """Download FRED series (CSV endpoint, no API key needed)."""
    frames = []
    for sid in series_ids:
        df = _fred_csv(sid)
        df["value"] = pd.to_numeric(df["value"], errors="coerce")   # '.' -> NaN
        df["Date"] = _dt(df["Date"])
        df["series"] = sid
        frames.append(df.dropna(subset=["value"]))
        print(f"[data] FRED {sid}: {len(frames[-1])} observations")
    return pd.concat(frames, ignore_index=True)


# ------------------------------------------------------ incremental store
def _merge(old, new, keys):
    if old is None:
        return new.sort_values(keys).reset_index(drop=True)
    both = pd.concat([old, new], ignore_index=True)
    both = both.drop_duplicates(subset=keys, keep="last")      # newest wins
    return both.sort_values(keys).reset_index(drop=True)


def update_store(data_dir=None, force_full=False):
    """Incremental update of prices.parquet and macro.parquet. Returns both frames."""
    data_dir = Path(data_dir or C.DATA_DIR)
    data_dir.mkdir(parents=True, exist_ok=True)
    pf, mf = data_dir / C.PRICES_FILE, data_dir / C.MACRO_FILE

    old_p = pd.read_parquet(pf) if (pf.exists() and not force_full) else None
    everything = C.BANKS + C.BENCH
    # a ticker needs a FULL download if it is missing or its stored history is clearly
    # incomplete (e.g. an earlier run failed and only saved a few recent days)
    counts = old_p["Ticker"].value_counts() if old_p is not None else pd.Series(dtype=int)
    have = {t for t in everything if counts.get(t, 0) >= MIN_STORED_ROWS}
    need_full = [t for t in everything if t not in have]
    recent = [t for t in everything if t in have]             # already stored -> only new days
    parts = []
    if need_full:
        print(f"[data] full download from {C.START_DATE}: {need_full}")
        parts.append(download_prices(need_full, C.START_DATE))
    if recent:
        start = (old_p[old_p["Ticker"].isin(recent)]["Date"].max()
                 - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
        print(f"[data] incremental update from {start}")
        parts.append(download_prices(recent, start))
    new_p = pd.concat(parts, ignore_index=True)
    prices = _merge(old_p, new_p, ["Ticker", "Date"])
    prices.to_parquet(pf)

    # macro series are tiny: refresh fully (FRED revises values); if FRED cannot be
    # reached but we already have a stored copy, keep working with the stored copy
    try:
        macro = download_fred(list(C.FRED_SERIES))
        macro.to_parquet(mf)
    except Exception as e:
        if not mf.exists():
            raise
        print(f"[data] WARNING: FRED unreachable ({e}); using stored macro file")
        macro = pd.read_parquet(mf)
    print(f"[data] prices {prices.shape}, macro {macro.shape}, last day "
          f"{prices['Date'].max().date()}")
    return prices, macro


def load_store(data_dir=None):
    data_dir = Path(data_dir or C.DATA_DIR)
    return (pd.read_parquet(data_dir / C.PRICES_FILE),
            pd.read_parquet(data_dir / C.MACRO_FILE))


# ------------------------------------------------- regime "file on drive"
def load_prebuilt_dataset(path=None, drive_id=None, data_dir=None):
    """Regime 2: read an already processed dataset (no download, no transformations).

    `path` = local parquet; `drive_id` = id of a public Google Drive file.
    """
    data_dir = Path(data_dir or C.DATA_DIR)
    data_dir.mkdir(parents=True, exist_ok=True)
    target = Path(path) if path else data_dir / C.DATASET_FILE
    if not target.exists():
        drive_id = drive_id or C.DRIVE_DATASET_ID
        if not drive_id:
            raise FileNotFoundError(
                f"{target} not found. Provide --dataset-file or set BANKS_DATASET_ID.")
        import gdown
        gdown.download(id=drive_id, output=str(target), quiet=False)
    return pd.read_parquet(target)
