"""Central configuration of the project (universe, macro series, horizons, costs).

Everything that a reviewer may want to change lives here.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------- universe
# 10 large US banks (diversified business models) + 3 benchmarks.
BANKS = ["JPM", "BAC", "WFC", "C", "GS", "MS", "USB", "PNC", "TFC", "COF"]
BENCH = ["^GSPC", "XLF", "KBE"]          # S&P 500, Financials ETF, Bank ETF
START_DATE = "2005-01-01"

# ------------------------------------------------------------ macro (FRED)
# series -> publication lag in days (we only use a value once it was public,
# otherwise the model would "see the future": data leakage).
FRED_SERIES = {
    "FEDFUNDS": 35,   # monthly average, published early next month
    "DGS1": 1,        # daily 1-year Treasury yield
    "DGS10": 1,       # daily 10-year Treasury yield
    "CPILFESL": 45,   # monthly core CPI, published mid next month
    "UNRATE": 35,     # monthly unemployment rate
}

# ----------------------------------------------------------- trading setup
HORIZON = 30          # trading days ahead (target = growth over next 30 days)
STAKE = 100.0         # $ per signal in the vector simulation (as in the course)
FEE = 0.002           # 0.2% round trip (0.1% buy + 0.1% sell)
TOP_K = 3             # sim2: max new positions per day (best probabilities)
STOP_LOSS = 0.08      # exact simulation: exit at -8%
TRAIN_PROP, VAL_PROP = 0.70, 0.15   # test = remaining 15%

# ---------------------------------------------------------------- storage
# Data is stored OUTSIDE the repository (Drive / local folder / database).
DATA_DIR = Path(os.environ.get("BANKS_DATA_DIR", "./data_local"))
REPORT_DIR = Path(os.environ.get("BANKS_REPORT_DIR", "./reports"))

PRICES_FILE = "prices.parquet"
MACRO_FILE = "macro.parquet"
DATASET_FILE = "dataset.parquet"
PREDICTIONS_FILE = "predictions.parquet"

# Optional: public Google Drive file id of a prebuilt dataset.parquet
# (used by --mode file). Can also be set with env var BANKS_DATASET_ID.
DRIVE_DATASET_ID = os.environ.get("BANKS_DATASET_ID", "")

# ------------------------------------------------------------- features
NUMERICAL = [
    # price / momentum (per bank)
    "growth_1d", "growth_5d", "growth_10d", "growth_30d", "growth_90d",
    "sma10_ratio", "sma20_ratio", "sma50_ratio", "sma200_ratio",
    "vol_20d", "vol_60d", "rsi14", "range_pos_252", "drawdown_252",
    "volume_z60", "gap_open", "hl_range",
    # relative strength vs. benchmarks
    "rel_kbe_30d", "rel_spx_30d",
    # market context
    "spx_growth_30d", "kbe_growth_30d", "xlf_growth_30d", "spx_vol_20d",
    # macro / interest-rate block (the heart of the thesis)
    "fedfunds", "fedfunds_chg_3m", "dgs1", "dgs10", "curve_10y_1y",
    "dgs10_chg_30d", "cpi_yoy", "unrate", "unrate_chg_6m",
]
TARGET_RET = "growth_future_30d"
TARGET = "is_positive_growth_30d_future"
TARGET_MIN = "min_growth_future_30d"      # worst point in next 30d (stop-loss sim)
