"""Step 4 - TRADING SIMULATION.

sim1  vector simulation   : $100 on EVERY positive signal, 0.2% fees (course method)
sim2  vector simulation   : only the TOP_K best-probability signals per day (new strategy)
exact exact simulation    : day-by-day loop, capital reinvested, max TOP_K new positions
                            per day, 30-day holding, optional stop-loss, vs. benchmarks
"""
import numpy as np
import pandas as pd

from . import config as C


def _years(test):
    return max((test["Date"].max() - test["Date"].min()).days / 365.25, 0.1)


# ------------------------------------------------------ vector simulations
def vector_sim(test, pred_cols, proba_map=None, top_k=None, label="sim1"):
    """Aggregated results per prediction column on the TEST period."""
    years, rows = _years(test), []
    for pc in pred_cols:
        sel = test[test[pc] == 1]
        if top_k:
            sel = (sel.sort_values(["Date", proba_map[pc]], ascending=[True, False])
                      .groupby("Date").head(top_k))
        n = len(sel)
        if n == 0:
            rows.append({"strategy": label, "prediction": pc, "trades": 0})
            continue
        gross = float(((sel[C.TARGET_RET] - 1) * C.STAKE).sum())
        fees = n * C.STAKE * C.FEE
        net = gross - fees
        per_day = sel.groupby("Date").size()
        capital = C.STAKE * C.HORIZON * per_day.quantile(0.75)
        cagr = ((capital + net) / capital) ** (1 / years) if capital + net > 0 else np.nan
        rows.append({"strategy": label, "prediction": pc, "trades": n,
                     "win_rate": float((sel[C.TARGET_RET] > 1).mean()),
                     "avg_ret_30d": float(sel[C.TARGET_RET].mean() - 1),
                     "gross_rev": gross, "fees": fees, "net_rev": net,
                     "avg_trades_per_day": float(per_day.mean()),
                     "capital_needed": capital, "CAGR": cagr})
    return pd.DataFrame(rows)


# ------------------------------------------------------- exact simulation
def metrics_from_series(equity):
    """CAGR, Sharpe (rf=0) and max drawdown from an equity/price series."""
    equity = equity.dropna()
    ret = equity.pct_change().dropna()
    years = max((equity.index[-1] - equity.index[0]).days / 365.25, 0.1)
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / years)
    sharpe = ret.mean() / ret.std() * np.sqrt(252) if ret.std() > 0 else np.nan
    mdd = (equity / equity.cummax() - 1).min()
    return {"CAGR": cagr, "Sharpe": sharpe, "MaxDrawdown": mdd,
            "final_value": equity.iloc[-1]}


def exact_sim(test, pred_col, proba_col, k=C.TOP_K, hold=C.HORIZON,
              initial=10_000.0, fee=C.FEE, stop=C.STOP_LOSS):
    """Day-by-day simulation with reinvestment of gains.

    * each day: close the positions that reach `hold` days, then open up to `k` new ones
      (highest probability among signals);
    * position size = equity / (k * hold)  -> capital is used efficiently and grows
      with the gains (reinvestment);
    * stop-loss (approximation): if the worst point of the next 30 days was <= -stop,
      the position is closed at -stop.
    Equity is realised equity (cash + invested at cost); it moves when positions close.
    """
    dates = sorted(test["Date"].unique())
    cand = (test[test[pred_col] == 1]
            .sort_values(["Date", proba_col], ascending=[True, False])
            .groupby("Date").head(k))
    by_date = {d: g for d, g in cand.groupby("Date")}
    cash, open_pos, curve, invested_share, n_trades, wins = initial, [], [], [], 0, 0
    for i, d in enumerate(dates):
        still = []
        for p in open_pos:
            if p["exit_i"] <= i:
                cash += p["value"] * p["mult"] * (1 - fee / 2)
            else:
                still.append(p)
        open_pos = still
        invested = sum(p["amount"] for p in open_pos)
        total = cash + invested
        if d in by_date:
            size = total / (k * hold)
            for _, row in by_date[d].iterrows():
                amt = min(size, cash)
                if amt <= 0:
                    break
                mult = row[C.TARGET_RET]
                if stop and row[C.TARGET_MIN] <= 1 - stop:
                    mult = 1 - stop
                cash -= amt
                open_pos.append({"exit_i": i + hold, "amount": amt,
                                 "value": amt * (1 - fee / 2), "mult": mult})
                n_trades += 1
                wins += int(mult > 1)
        invested = sum(p["amount"] for p in open_pos)
        curve.append(cash + invested)
        invested_share.append(invested / (cash + invested))
    for p in open_pos:                       # close what is left at the end
        cash += p["value"] * p["mult"] * (1 - fee / 2)
    curve[-1] = cash
    eq = pd.Series(curve, index=pd.to_datetime(dates))
    out = metrics_from_series(eq)
    out.update({"prediction": pred_col, "trades": n_trades,
                "win_rate": wins / n_trades if n_trades else np.nan,
                "avg_exposure": float(np.mean(invested_share))})
    return out, eq


def benchmark_metrics(prices, tickers, start, end):
    rows = {}
    for t in tickers:
        s = prices[prices["Ticker"] == t].set_index("Date")["Close"].sort_index()
        s = s[(s.index >= start) & (s.index <= end)]
        rows[t] = metrics_from_series(s)
    return rows
