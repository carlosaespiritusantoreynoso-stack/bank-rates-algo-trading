# Bank stocks vs. interest rates: an end-to-end algo-trading system

Final project of the **Stock Markets Analytics Zoomcamp 2026** (DataTalks.Club).
A system that downloads data, builds a dataset, trains models, simulates a trading strategy and
produces **daily buy signals for large US bank stocks** depending on the interest-rate environment.

## 1. Problem

**Question.** Bank profits depend on the level and shape of interest rates (net interest margin,
credit quality, funding costs). Does the interest-rate regime (Fed funds trend, 10Y-1Y yield curve,
inflation, unemployment), combined with price momentum and market context, help to predict which
banks will go up over the **next 30 trading days**?

**End goal / how it is used.** Every trading day after the close, the system outputs the banks
(top 3 by probability) that the chosen decision rule says to buy and hold for ~30 trading days.
The output is a small CSV (and optionally a Telegram message). It is a research tool, not
financial advice.

**What is different from the course setup.** Instead of "largest stocks, one-week strategy":
* a **sector-specific** universe (10 US banks) with a **macro-driven thesis** (rate regimes);
* macro series are used **only after their real publication date** (publication lags in
  `src/config.py`), so the model never sees information that was not yet public;
* regime dummies (hiking / cutting cycle, inverted curve, high-volatility market);
* strategies that cap the number of simultaneous new trades (top-3 per day) and use a stop-loss.

## 2. Data sources and features

| Source | Content | Access |
|---|---|---|
| Yahoo Finance (`yfinance`) | daily adjusted OHLCV of JPM, BAC, WFC, C, GS, MS, USB, PNC, TFC, COF + benchmarks ^GSPC, XLF, KBE | API |
| FRED (CSV endpoint, no key) | FEDFUNDS, DGS1, DGS10, CPILFESL, UNRATE | HTTP |

**32 numeric features + 31 dummies** (see `src/config.py::NUMERICAL` and `src/features.py`):
* *Momentum / price:* growth over 1, 5, 10, 30, 90 days; price / SMA 10-20-50-200; 20d and 60d volatility; RSI-14;
  position in the 52-week range; drawdown from the 52-week high; volume z-score; opening gap; high-low range.
* *Relative strength:* bank 30d growth minus KBE and minus S&P 500.
* *Market context:* S&P 500, XLF and KBE 30d growth; S&P 500 20d volatility.
* *Interest-rate block:* Fed funds level and 3-month change; 1Y and 10Y yields; 10Y-1Y curve;
  30-day change of the 10Y yield; core CPI year-over-year; unemployment rate and its 6-month change.
* *Dummies:* month, weekday, ticker, and 4 regimes (`reg_hiking`, `reg_cutting`, `reg_curve_inverted`, `reg_high_vol`).

**Target:** `is_positive_growth_30d_future` = 1 if the bank's close 30 trading days later is above today's close.
`growth_future_30d` (the return) is used only to simulate trades.

> Data files are **not** in this repository (course rule). They are created in `BANKS_DATA_DIR`
> (default `./data_local`, in `.gitignore`) and can live on Google Drive.

## 3. Workflow (one module per step)

```
run_pipeline.py            CLI: --mode download|file|synthetic  --step data,features,train,simulate,signals
src/config.py              universe, macro series + publication lags, horizons, fees, paths
src/data.py                1. incremental download (yfinance + FRED) into parquet; prebuilt-file loader
src/features.py            2. unified dataframe, features, dummies, target, chronological split
src/analysis.py            3. EDA: target summary, correlations, precision by group
src/model.py               4. Decision Tree, Random Forest, Logistic Regression + thresholds
src/simulate.py            5. sim1 / sim2 vector simulations + exact simulation + benchmarks
src/signals.py             6. latest signals (the cron output)
src/notify.py, broker.py   Telegram messages; optional Alpaca PAPER orders (dry run by default)
notebooks/01_end_to_end_workflow.ipynb   the notebook that calls all of the above
scripts/daily_job.sh       cron job
tests/test_pipeline.py     smoke tests (synthetic data, leakage / lag / split checks)
```

**Models.** Decision Tree, Random Forest and Logistic Regression (scaled). Hyper-parameters are tuned
on the validation period (precision of the positive class), then each model is refitted on
train+validation. Split is **chronological** 70/15/15 (no shuffling). Custom decision rules turn
probabilities into signals: DT 0.55/0.65, RF 0.55/0.60/0.65, LR 0.55/0.60/0.65, and an
RF+LR ensemble at 0.60. Two baselines are included: "buy every bank every day" and a simple
30-day momentum rule.

**Simulations (test period only).**
* `sim1`: $100 on every positive signal, 0.2% round-trip fees, CAGR on the capital needed (course method).
* `sim2`: same, but only the **top 3 probabilities per day** (new empirical strategy).
* `exact`: day-by-day loop with **reinvestment** of gains, position size = equity / (3 x 30),
  max 3 new positions per day, 30-day holding, **8% stop-loss**, compared with buy & hold of
  ^GSPC, XLF and KBE (CAGR, Sharpe, max drawdown).

## 4. How to run

**Colab (fastest)**
```python
!git clone https://github.com/carlosaespiritusantoreynoso-stack/bank-rates-algo-trading.git
%cd bank-rates-algo-trading
!pip install -q -r requirements.txt
!python run_pipeline.py --mode download --step all
```
Then open `notebooks/01_end_to_end_workflow.ipynb` for the explained version.

**Local**
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export BANKS_DATA_DIR=$HOME/bank_rates_data            # outside the repo
python run_pipeline.py --mode download --step all
python tests/test_pipeline.py                          # optional, no internet needed
```

**Two regimes**
1. `--mode download`: downloads / **incrementally updates** the data (only missing days are requested), transforms, trains, simulates, predicts.
2. `--mode file --dataset-file dataset.parquet` (or `--drive-id <google drive file id>`): reads an already processed dataset, skipping download and transformations (easy to replicate, but without the newest data).

**Cron job (daily signals for the last available day).** `scripts/daily_job.sh`, e.g. every weekday after the US close:
```
30 18 * * 1-5  /path/to/bank-rates-algo-trading/scripts/daily_job.sh >> /path/to/job.log 2>&1
```
Each run updates the data, rebuilds features, retrains, and writes `signals/signals_<date>.csv` in `BANKS_DATA_DIR`
(the last 30 days have no known outcome yet: they are used only for prediction).

**Telegram (monitoring).** Create a bot with @BotFather, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, add `--notify`.

**Broker (optional).** `--place-orders` prints Alpaca *paper* orders (dry run); `--live-orders` sends them to the paper account (needs `ALPACA_KEY_ID`, `ALPACA_SECRET_KEY`). This part is untested against a real account.

**Docker.** `docker build -t bank-rates .` and run as described in the `Dockerfile`.

## 5. Results

<!-- RESULTS-START -->
The full, regenerated report is in [`reports/summary.md`](reports/summary.md)
(tables: correlations, sim1, sim2, exact simulation, benchmarks, precision by bank and by month),
plus CSVs in `reports/`.
<!-- RESULTS-END -->

## 6. Limitations (read before trusting any number)
* The chosen strategy is selected on the **test** period, so its performance is optimistic. The honest validation is forward (live) use of the daily signals.
* Only 10 large banks and ~20 years: the dataset is ~50k rows, not millions; the test period is a single market regime sequence.
* yfinance data is adjusted and free: survivorship (only banks that still exist) and data-quality issues are possible.
* Exact-simulation Sharpe and drawdown use **realised** equity (it changes only when a position closes), so they look smoother than a mark-to-market curve. Compare CAGR first.
* Stop-loss is approximated with the worst close of the next 30 days (no intraday data); fees are a flat 0.2% round trip, no slippage or taxes.
* Not financial advice.
