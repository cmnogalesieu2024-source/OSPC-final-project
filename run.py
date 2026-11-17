"""Run one version of the simulation and append one CSV row per repetition.

Example:
    python run.py --version threads --workers 8 --paths 100000 --reps 5
"""

import argparse
import csv
import datetime
import importlib
import os
import platform
import socket
import sys
import time

from core.chunks import make_tasks
from core.model import Params

VERSIONS = ["sequential", "threads", "processes", "numpy_vec"]

FIELDS = [
    "version", "python", "gil_enabled", "workers", "paths", "chunks", "rep",
    "startup_s", "compute_s", "hits", "probability", "node", "slurm_job_id",
    "load_1min", "date",
]


def gil_enabled() -> bool:
    check = getattr(sys, "_is_gil_enabled", None)
    return True if check is None else check()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", choices=VERSIONS, required=True)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--paths", type=int, default=100_000)
    ap.add_argument("--chunks", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--params", default="data/params.json")
    ap.add_argument("--terminal", action="store_true",
                    help="check only the end-of-year price")
    ap.add_argument("--out", default="results/runs.csv")
    args = ap.parse_args(argv)

    t_load = time.perf_counter()
    if not os.path.exists(args.params):
        sys.exit(f"{args.params} not found: run scripts/get_data.py first, "
                 "or pass --params data/params.example.json for a test")
    p = Params.from_json(args.params)
    if args.terminal:
        p = Params(**{**p.__dict__, "terminal": True})
    tasks = make_tasks(args.paths, args.chunks, args.seed)
    run = importlib.import_module(f"versions.{args.version}").run
    load_s = time.perf_counter() - t_load

    new_file = not os.path.exists(args.out)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for rep in range(1, args.reps + 1):
            hits, startup_s, compute_s = run(p, tasks, args.workers)
            row = {
                "version": args.version,
                "python": platform.python_version(),
                "gil_enabled": gil_enabled(),
                "workers": args.workers,
                "paths": args.paths,
                "chunks": len(tasks),
                "rep": rep,
                "startup_s": f"{startup_s:.6f}",
                "compute_s": f"{compute_s:.6f}",
                "hits": hits,
                "probability": f"{hits / args.paths:.6f}",
                "node": socket.gethostname(),
                "slurm_job_id": os.environ.get("SLURM_JOB_ID", ""),
                "load_1min": f"{os.getloadavg()[0]:.2f}",
                "date": datetime.datetime.now().isoformat(timespec="seconds"),
            }
            writer.writerow(row)
            f.flush()
            print(f"{args.version} workers={args.workers} rep={rep} "
                  f"compute={compute_s:.2f}s startup={startup_s:.3f}s "
                  f"p={hits / args.paths:.4f} (setup {load_s:.2f}s)")


if __name__ == "__main__":
    main()
