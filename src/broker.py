"""Optional broker connection (Alpaca PAPER trading API).

SAFE BY DEFAULT: `dry_run=True` only prints the orders. It has NOT been tested against
a live account by the author; use paper trading keys only
(ALPACA_KEY_ID, ALPACA_SECRET_KEY).
"""
import os

import requests

BASE = "https://paper-api.alpaca.markets"


def place_orders(signals, notional_per_trade=100.0, dry_run=True):
    """signals: dataframe with a 'Ticker' column (one market order per row)."""
    for t in signals["Ticker"]:
        order = {"symbol": t, "notional": notional_per_trade, "side": "buy",
                 "type": "market", "time_in_force": "day"}
        if dry_run:
            print(f"[broker][dry-run] would send: {order}")
            continue
        h = {"APCA-API-KEY-ID": os.environ["ALPACA_KEY_ID"],
             "APCA-API-SECRET-KEY": os.environ["ALPACA_SECRET_KEY"]}
        r = requests.post(f"{BASE}/v2/orders", json=order, headers=h, timeout=30)
        print(f"[broker] {t}: {r.status_code} {r.text[:120]}")
