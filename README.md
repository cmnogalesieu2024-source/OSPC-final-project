# Removing the GIL: Measuring Python's Parallel Performance

OSPC group project, Parallel Data Analytics on the HPC Cluster (Prof. Turilli).
Team: Manuel Abello, Eva Gomez, Hiroyuki Sen, Clara Nogales, Ismail Benabdallah, Angelo Pascarella.

**Question:** what is the chance that Alphabet's (GOOGL) share price rises more
than 30% or falls more than 20% at any point during 2027?

We answer it with a Monte Carlo simulation (geometric Brownian motion, one
trading day at a time) and run the same pure-Python loop in five ways:

| Version | File | Python | What it shows |
| --- | --- | --- | --- |
| Sequential | `versions/sequential.py` | 3.14 and 3.14t | Reference result and time |
| Threads (GIL) | `versions/threads.py` | 3.14 | Threads take turns: no speedup |
| Threads (no GIL) | `versions/threads.py` | 3.14t | Same code, real parallel speedup |
| Processes | `versions/processes.py` | 3.14 | Parallel, but workers cost time to start |
| NumPy | `versions/numpy_vec.py` | 3.14 | Vectorized across paths, then over processes |

Our additional technique is **free-threaded Python (3.14t)**.

## Repository layout

```
run.py              command-line entry point, appends one CSV row per run
core/model.py       price model, the hot loop, exact answer for tests
core/chunks.py      splits paths into chunks, one random stream per chunk
versions/           sequential, threads, processes, numpy_vec
tests/              automated checks: every version vs the baseline
jobs/               environment setup and Slurm job scripts
analysis/           performance model fit (predict, then measure)
scripts/get_data.py downloads prices and estimates mu and sigma
data/               googl.csv and params.json (committed, small)
results/            raw CSVs from the cluster, one row per run
report/  slides/
```

## 1. Set up (once, on the cluster)

Clone the repository in the JupyterLab terminal, then:

```bash
bash jobs/setup_env.sh
```

This installs [uv](https://docs.astral.sh/uv/) if needed and creates two
environments: `.venv-gil` (CPython 3.14, with the GIL) and `.venv-ft`
(CPython 3.14t, free-threaded). The last lines it prints must say
`GIL enabled: True` for `.venv-gil` and `GIL enabled: False` for `.venv-ft`.

Note: `uv venv --python 3.14` can pick the free-threaded build if both are
installed, which is why the script names the GIL build in full.

## 2. Data

`data/params.json` holds the mean and standard deviation of GOOGL's daily log
returns. It is created once, on a laptop with internet:

```bash
pip install yfinance
python scripts/get_data.py --end 2026-11-30
git add data/googl.csv data/params.json
```

`data/params.example.json` has illustrative values for testing before the real
file exists: add `--params data/params.example.json` (or
`PARAMS=data/params.example.json` before `sbatch`).

## 3. Quick test (under 5 minutes)

```bash
sbatch jobs/quick_test.sbatch
```

It runs the tests on both interpreters and every version on 50,000 paths,
writing `results/quick_test.csv`. To run the tests by hand:

```bash
.venv-gil/bin/python -m pytest -q tests/
.venv-ft/bin/python -m pytest -q tests/
```

## 4. Experiments

Every measurement runs as a batch job. Each job sets `OMP_NUM_THREADS=1` (and
the BLAS equivalents), so NumPy does not start extra threads inside workers.

```bash
sbatch jobs/characterize.sbatch               # /usr/bin/time -v, strace -c, cProfile
sbatch jobs/strong_scaling.sbatch gil sequential   # with WORKERS=1
sbatch jobs/strong_scaling.sbatch gil threads
sbatch jobs/strong_scaling.sbatch ft  threads
sbatch jobs/strong_scaling.sbatch gil processes
sbatch jobs/strong_scaling.sbatch gil numpy_vec
sbatch jobs/weak_scaling.sbatch   ft  threads     # and the other versions
sbatch -w haskell jobs/chunk_size.sbatch           # 32/100/1000/10000 chunks, 32 workers
```

Strong scaling uses 1, 2, 4, 8, 16, 32 and 64 workers on 64 CPUs (32 physical
cores with 2 hardware threads each). Override with `PATHS=...`, `WORKERS="..."`
or `REPS=...`, e.g. `WORKERS=1 sbatch jobs/strong_scaling.sbatch gil sequential`.

**Size:** set `PATHS` so the sequential baseline takes at least 10 minutes on
one core. Measure it first: time 1,000,000 paths and scale linearly. Many paths
hit a threshold early and stop, so the time per path depends on the parameters.
Measured on the cluster (job 31975, real GOOGL parameters): 10.3 s per million
paths with +20%/-10%; the +30%/-20% thresholds make paths about 2.1 times longer,
so about 21.5 s per million. A second calibration on a busy node (job 32127,
node load about 430) measured 37.5 s per million, so the default of 32,000,000
paths gives a baseline of 11.5 to 20 minutes, above the 10-minute minimum either
way. The GIL threads job gets no speedup, so one job with all 7 worker counts and
5 repetitions could take about 12 hours, over the 8-hour limit. Keep `REPS=5`
(the brief requires at least five repetitions) and split it into four jobs:

```bash
WORKERS="1 2"   sbatch jobs/strong_scaling.sbatch gil threads
WORKERS="4 8"   sbatch jobs/strong_scaling.sbatch gil threads
WORKERS="16 32" sbatch jobs/strong_scaling.sbatch gil threads
WORKERS="64"    sbatch jobs/strong_scaling.sbatch gil threads
```

*The paragraph above starting "A second calibration" and this command block were generated by Claude (claude.ai). The prompts used include: "back test this and see if there is anything wrong with this with the blackboard instructions" and "lets start with what hiro needs to do. what needs to be done first, step by step".*

### Running one version by hand

```bash
.venv-ft/bin/python run.py --version threads --workers 8 --paths 1000000 --reps 5
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--version` | sequential, threads, processes, numpy_vec | required |
| `--workers` | threads or processes | 1 |
| `--paths` | number of simulated paths (the size parameter) | 100000 |
| `--chunks` | units of work; each has its own random stream | 1000 |
| `--seed` | root seed | 2027 |
| `--reps` | repetitions | 1 |
| `--terminal` | check only the end-of-year price | off |
| `--out` | CSV to append to | results/runs.csv |

Each CSV row has: version, python, gil_enabled, workers, paths, chunks, rep,
startup_s (starting the pool), compute_s (computation only), hits,
probability, node, slurm_job_id, load_1min and date.

## 5. Analysis

```bash
.venv-gil/bin/python analysis/fit_model.py results/strong_scaling.csv \
    --fit-upto 8 --save results/predictions.csv
```

It fits `time = serial + parallel / workers + overhead × workers` to the runs
with 1, 2, 4 and 8 workers, predicts the rest, and prints speedup, efficiency and
the Karp-Flatt serial fraction next to the measured times. Commit the
predictions **before** the large runs finish.

Then make every plot and summary table of the report from the CSVs:

    .venv-gil/bin/python analysis/plots.py

It reads results/strong_scaling.csv and results/weak_scaling.csv (a missing
file is skipped) and writes to results/plots/: compute time, speedup and
efficiency against workers, the time to start the workers (overhead measured
directly), weak scaling, and strong_summary.csv / weak_summary.csv with the
median, min, max and quartiles of every configuration. Speedup is measured
against the sequential run of the same Python when it exists.

The cost of the answer, for the business slide:

    .venv-gil/bin/python analysis/cost_chart.py

It reads results/strong_scaling.csv and writes to results/plots/: cost_chart.png
(time to answer against core-hours, one line per version, labelled by number of
workers), time_saved.png (minutes saved against workers) and cost_summary.csv
(time to answer, time saved, speedup, core-hours, core-hours billed for the 64
reserved CPUs, and core-hours per hour saved).

## How we know the results are correct

- The paths are split into a fixed number of chunks, and each chunk gets its
  own random stream from `numpy.random.SeedSequence.spawn`. A chunk always
  draws the same numbers, whichever worker runs it.
- Each chunk returns an integer count of hits, summed in chunk order. So all
  pure-Python versions give **exactly** the same count for any number of workers.
- NumPy uses another generator, so it must agree within 4 standard errors.
- In `--terminal` mode the model has an exact answer, which the simulation
  must match within 4 standard errors.
- With zero volatility the answer is known by hand.

## Team

| Person | Name | Role |
| --- | --- | --- |
| 1 | Clara Nogales | Lead developer A: baseline, shared modules, threads |
| 2 | Angelo Pascarella | Lead developer B: processes, NumPy, free-threaded environment |
| 3 | Hiroyuki Sen | Tests, then cluster runs and README checks |
| 4 | Eva Gomez | Profiling, performance model, plots |
| 5 | Manuel Abello | Characterization jobs, report |
| 6 | Ismail Benabdallah | Technique experiments, cost chart, slides, teaching |

## Use of generative AI

We acknowledge our use of generative AI following the course AI policy:

- **Code:** every code block generated by an AI tool must have a comment just before it in
  the source file: "This following code block was generated by [AI system]. The
  prompts used include [list of prompts]."
- **Text:** AI-generated text in this README and in the report is quoted or marked,
  followed by: "This text was generated by [AI system]. The prompts used include
  [list of prompts]."
- We check every AI output we keep: the tests must pass, and every number we
  report comes from our own runs on the cluster.

Each member records their own use:

| Member | Tool | Used for |
| --- | --- | --- |
| Clara Nogales | Claude Code | To be completed by Clara (initial skeleton in core/, versions/, tests/, jobs/; commits 5f848b8 and 2ddf9e1, author "Claude") |
| Angelo Pascarella | Claude (Anthropic) | Checking the repository against the assignment brief; jobs/chunk_size.sbatch and analysis/chunk_size.py (marked in the files); the draft of report/parallel_design.md (marked there); the commands for the strong-scaling jobs. Angelo runs every job on the cluster himself and checks the outputs against the CSVs. |
| Hiroyuki Sen | Claude | Checking the repository against the assignment brief. the calibration job and the GIL-threads strong scaling jobs. the README calibration text in Section 4 (marked there). Hiro ran every command and job on the cluster and checked the results against the job outputs. |Checking the repository against the assignment brief: analysis/fit_model.py fix (GIL/no-GIL labels, fit on 1–8 workers, Amdahl serial fraction) and analysis/plots.py (both marked in the file), the matplotlib line in jobs/setup_env.sh and the README paragraph on plots.py.
| Eva Gomez |Claude|Checking the repository against the assignment brief; analysis/fit_model.py fix (GIL/no-GIL labels, fit on 1–8 workers, Amdahl serial fraction) and analysis/plots.py (both marked in the file); the matplotlib line in jobs/setup_env.sh and the README paragraph on plots.py (marked there).
| Manuel Abello | ChatGPT (OpenAI,GPT-6) | guidance for setting up the Python environments with and without the GIL; running correctness tests; executing CPU characterization jobs on the HPC cluster using Slurm; interpreting execution time, CPU utilization, memory usage and profiling results; and troubleshooting Git and GitHub operations. |
| Ismail Benabdallah | Claude (Anthropic, Cowork with Claude in Chrome) | Planning his tasks from the assignment brief and the team plan; analysis/cost_chart.py (marked in the file); the weak-scaling job commands. Ismail runs every job on the cluster himself and checks the outputs against the CSVs. |
