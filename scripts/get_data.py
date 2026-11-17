"""Download Alphabet's daily prices and estimate the model parameters.

Run once on a laptop (needs internet and `pip install yfinance`), then
commit data/googl.csv and data/params.json so every run uses the same data.
The cluster never downloads anything.

    python scripts/get_data.py              # download + estimate
    python scripts/get_data.py --no-download  # estimate from existing CSV
"""

import argparse
import csv
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.model import Params  # noqa: E402

CSV_PATH = "data/googl.csv"
PARAMS_PATH = "data/params.json"


def download(start="2015-01-01", end=None):
    import yfinance as yf

    df = yf.download("GOOGL", start=start, end=end, auto_adjust=True,
                     progress=False)
    if df.empty:
        sys.exit("download failed: no prices returned (check your internet)")
    close = df["Close"].squeeze()
    with open(CSV_PATH, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "close"])
        for date, price in close.items():
            w.writerow([date.date().isoformat(), f"{float(price):.6f}"])
    print(f"saved {len(close)} days to {CSV_PATH}")


def estimate():
    with open(CSV_PATH) as f:
        prices = [float(r["close"]) for r in csv.DictReader(f)]
    rets = [math.log(b / a) for a, b in zip(prices, prices[1:])]
    p = Params(mu=statistics.fmean(rets), sigma=statistics.stdev(rets))
    p.to_json(PARAMS_PATH)
    print(f"{len(rets)} daily returns: mu={p.mu:.6f} sigma={p.sigma:.6f} "
          f"-> {PARAMS_PATH}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--end", default=None, help="last date, e.g. 2026-11-30")
    args = ap.parse_args()
    if not args.no_download:
        download(end=args.end)
    estimate()
