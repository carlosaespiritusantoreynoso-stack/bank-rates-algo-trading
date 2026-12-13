#!/usr/bin/env bash
# Daily job: update data incrementally, retrain, simulate, and publish today's signals.
# Crontab (every weekday at 18:30 US/Eastern, after the market close):
#   30 18 * * 1-5  /path/to/bank-rates-algo-trading/scripts/daily_job.sh >> /path/to/job.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
export BANKS_DATA_DIR="${BANKS_DATA_DIR:-$HOME/bank_rates_data}"   # OUTSIDE the repo
# optional: export TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=...
python run_pipeline.py --mode download --step all --notify
