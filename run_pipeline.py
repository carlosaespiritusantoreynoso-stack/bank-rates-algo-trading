#!/usr/bin/env python
"""Command line entry point of the whole system (use it from cron).

Regimes
  --mode download   download/update data from yfinance + FRED (incremental), then transform
  --mode file       read an already processed dataset (local file or Google Drive id)
  --mode synthetic  fake data, only to smoke-test the code

Examples
  python run_pipeline.py --mode download --step all
  python run_pipeline.py --mode file --dataset-file /content/drive/MyDrive/dataset.parquet
  python run_pipeline.py --mode download --step data,features,train,signals --notify
"""
import argparse

from src import pipeline

STEPS = ["data", "features", "train", "simulate", "signals"]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["download", "file", "synthetic"], default="download")
    ap.add_argument("--step", default="all", help="all or comma list of " + ",".join(STEPS))
    ap.add_argument("--dataset-file", default=None, help="parquet with the processed dataset")
    ap.add_argument("--drive-id", default=None, help="public Google Drive id of the dataset")
    ap.add_argument("--notify", action="store_true", help="send signals to Telegram")
    ap.add_argument("--place-orders", action="store_true", help="send orders to broker")
    ap.add_argument("--live-orders", action="store_true", help="NOT dry run (paper account)")
    a = ap.parse_args()

    steps = STEPS if a.step == "all" else a.step.split(",")
    if a.mode == "file":                      # regime 2: skip download + transformations
        steps = [s for s in steps if s not in ("data", "features")]
    for s in steps:
        print(f"\n===== STEP: {s} =====")
        if s == "data":
            pipeline.step_data(a.mode)
        elif s == "features":
            pipeline.step_features()
        elif s == "train":
            pipeline.step_train(a.dataset_file if a.mode == "file" else None,
                                a.drive_id if a.mode == "file" else None)
        elif s == "simulate":
            pipeline.step_simulate()
        elif s == "signals":
            pipeline.step_signals(a.notify, a.place_orders, dry_run=not a.live_orders)
        else:
            raise SystemExit(f"unknown step {s}")


if __name__ == "__main__":
    main()
