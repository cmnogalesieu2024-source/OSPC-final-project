"""Predict, then measure.

Fits  time(p) = a + b/p + c*p  to each version's median times at the
smallest worker counts, predicts the larger ones, and compares the
prediction with what was measured.

    a = serial time, b = work that splits across p workers,
    c = overhead that grows with each extra worker

Also reports speedup, efficiency and the Karp-Flatt serial fraction.

    python analysis/fit_model.py results/strong_scaling.csv
    python analysis/fit_model.py results/strong_scaling.csv --fit-upto 4 \
        --predict 8 16 32 64 --save results/predictions.csv
"""

import argparse
import csv
import statistics
from collections import defaultdict

import numpy as np


def load(path):
    times = defaultdict(list)
    with open(path) as f:
        for r in csv.DictReader(f):
            label = r["version"]
            if r["version"] == "threads":
                label += "-gil" if r["gil_enabled"] == "True" else "-nogil"
            times[(label, int(r["workers"]))].append(float(r["compute_s"]))
    return times


def fit(ps, ts):
    """Least squares for a, b, c in t = a + b/p + c*p."""
    ps = np.asarray(ps, dtype=float)
    X = np.column_stack([np.ones_like(ps), 1.0 / ps, ps])
    (a, b, c), *_ = np.linalg.lstsq(X, np.asarray(ts), rcond=None)
    return a, b, c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--fit-upto", type=int, default=4)
    ap.add_argument("--predict", type=int, nargs="*",
                    default=[1, 2, 4, 8, 16, 32, 64])
    ap.add_argument("--save", default=None)
    args = ap.parse_args()

    times = load(args.csv)
    rows = []
    for label in sorted({k[0] for k in times}):
        med = {p: statistics.median(v) for (l, p), v in times.items() if l == label}
        fit_ps = [p for p in sorted(med) if p <= args.fit_upto]
        if len(fit_ps) < 3 or 1 not in med:
            print(f"{label}: need runs at 3 worker counts up to "
                  f"{args.fit_upto}, including 1, to fit")
            continue
        a, b, c = fit(fit_ps, [med[p] for p in fit_ps])
        print(f"\n{label}: serial a={a:.2f}s  parallel b={b:.2f}s  "
              f"overhead c={c:.4f}s/worker")
        print(f"{'workers':>7} {'predicted':>10} {'measured':>9} "
              f"{'speedup':>8} {'effic.':>7} {'karp-flatt':>10}")
        for p in args.predict:
            pred = a + b / p + c * p
            meas = med.get(p)
            row = {"version": label, "workers": p, "predicted_s": f"{pred:.4f}",
                   "measured_median_s": "" if meas is None else f"{meas:.4f}"}
            line = f"{p:>7} {pred:>10.2f} "
            if meas is None:
                line += f"{'-':>9}"
            else:
                s = med[1] / meas
                e = s / p
                kf = (1 / s - 1 / p) / (1 - 1 / p) if p > 1 else float("nan")
                row.update(speedup=f"{s:.3f}", efficiency=f"{e:.3f}",
                           karp_flatt=f"{kf:.4f}")
                line += f"{meas:>9.2f} {s:>8.2f} {e:>7.2f} {kf:>10.3f}"
            print(line)
            rows.append(row)

    if args.save and rows:
        fields = ["version", "workers", "predicted_s", "measured_median_s",
                  "speedup", "efficiency", "karp_flatt"]
        with open(args.save, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        print(f"\nsaved {args.save}")


if __name__ == "__main__":
    main()
