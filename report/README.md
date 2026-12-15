# Removing the GIL: Measuring Python's Parallel Performance

Operational Systems & Parallel Computing · Final report · Group 1 · Prof. Matteo Turilli · 15 December 2026

**Team:** Clara Nogales, Eva Gómez, Hiroyuki Sen, Manuel Abello, Ismail Benabdallah, Angelo Pascarella

**Repository:** https://github.com/cmnogalesieu2024-source/OSPC-final-project

## 1. Question and Data

The Global Interpreter Lock (GIL) in standard CPython prevents multiple native threads from executing Python bytecode at the same time. However, this may negatively impact performance in CPU-bound tasks, such as Monte-Carlo financial simulations. We investigate the performance impact of disabling the GIL when estimating the probability of Alphabet's (GOOGL) share price rising by more than 30% or falling by more than 20% at any given point during 2027. We calibrate a geometric Brownian motion model using historical daily log returns, with prices stored in data/googl.csv and parameters in data/params.json.

The experiment simulates 32 million price paths divided into 1,000 chunks, stopping each path when either threshold is reached or the simulation period ends, estimating a 79.1% probability of crossing either threshold.

## 2. Workload Characterization, Baseline and Profiling

The workload was characterized using strace, /usr/bin/time -v and cProfile on the HPC cluster (Slurm job 32278). We measured 24.91 seconds of execution time, 99% single-core CPU utilization, 28 MB of peak memory usage, 24.71 seconds of user CPU time and 0.02 seconds of system CPU time. strace reported 2,357 system calls, with a total measured duration of 0.0047 s.

Using cProfile, approximately 117 million function calls were recorded across the program. The function simulate_chunk() took 25.28 seconds of cumulative execution time, with 20.37 seconds spent in random.gauss() and its subcalls.

Since simulate_chunk() accounts for 99.6% of profiled execution time and random.gauss() accounts for 80.6% of its cumulative time, the workload is CPU-bound and suitable for studying the performance impact of removing the GIL.

## 3. Parallel Design

Each unit of work is a chunk of 32,000 price paths, each a pure-Python loop over up to 252 trading days. The run is CPU-bound (99% CPU, 28 MB) and spends 99.6% of its time in simulate_chunk, so nearly all of it can be split across cores. All plain-Python versions run the same model on the same 1,000 chunks, so only the way chunks are run changes, and every run gives the identical hit count.

Processes give each worker its own interpreter and GIL. The main cost is starting workers; communication is tiny, since each returns just one hit count. Threads stay serial on 3.14 (GIL); on 3.14t they reach 8.2× at 16 workers, then slow down. NumPy replaces the loop with compiled array operations (10× faster on one core) over a process pool.

With 100 chunks, 32 workers need four rounds, so the run is 24% slower (load balance predicts 25%); from 1,000 chunks up, the difference is under 1%. Free-threaded threads stay near 138 s at any chunk count, so load balance is not their limit. OMP_NUM_THREADS=1 stops NumPy oversubscribing the cores.

## 4. Correctness

Before each run, we executed 12 tests (tests/test_equivalency.py) using pytest to compare parallel and sequential results on both Python versions.

For reproducibility, we divided 32 million paths into 1,000 chunks, generating random number streams using: numpy.random.SeedSequence.spawn. Each chunk uses its assigned stream, and hit counts are summed in chunk order, independent of completion order.

All pure-Python implementations use the same random number generation method as the sequential implementation. All 136 pure-Python runs across 1 to 64 workers (Slurm jobs 32018–32023 and 32128–32131) produced exactly 25,312,315 hits.

As NumPy uses a different random number generator, we accept results within four standard errors of the result. All 35 NumPy runs produced 25,312,188 hits, a difference of only 0.06 standard errors.

We also include a few tests that can be only triggered from the command line, for which the results can be known outside of our code. Zero volatility case can be calculated manually, while terminal mode is validated against a known closed form expression. And we also have a test that reverses the order of chunks and verifies that the result is the same.

## 5. Scaling Results

Each strong scaling experiment simulates 32 million paths. Speedup is measured against the sequential execution time of the corresponding interpreter. Sequential execution takes 778s with the GIL, and 942s without it.

Each configuration was repeated 5 times (eight for GIL threads), reporting min-max and median execution times. Hit counts were identical across each configuration. Wider variations coincide with high load on the shared node Julia (load average 260-440) or configurations spanning two nodes.

To check reproducibility, the whole pipeline was rerun on the cluster from a fresh clone of the repository following the README: all 12 tests passed both on 3.14 and 3.14t (job 46721, log in results/fresh_clone/), and every plot and table was regenerated from the CSV files.

### Strong scaling: time in seconds, median (min–max)

| Workers | NumPy | Processes | Threads, GIL (3.14) | Threads, no GIL (3.14t) |
|---|---|---|---|---|
| 1 | 77.2 (76.8–77.3) | 706.0 (701.5–711.7) | 788.3 (721.6–817.0) | 950.9 (944.8–958.5) |
| 2 | 38.8 (38.6–39.0) | 352.3 (350.0–355.7) | 809.8 (707.5–822.3) | 499.7 (497.8–504.0) |
| 4 | 19.2 (19.1–19.3) | 177.1 (174.4–177.2) | 729.8 (713.4–739.4) | 258.5 (255.8–262.1) |
| 8 | 10.1 (9.6–10.2) | 93.1 (89.7–97.6) | 719.3 (707.2–734.0) | 175.4 (140.7–181.3) |
| 16 | 4.98 (4.98–5.00) | 47.1 (47.0–47.8) | 721.4 (715.9–726.2) | 114.2 (107.4–116.4) |
| 32 | 2.57 (2.54–2.58) | 24.0 (23.3–24.5) | 720.4 (712.7–725.2) | 150.4 (147.0–153.6) |
| 64 | 1.66 (1.65–1.68) | 19.1 (19.0–19.8) | 721.2 (719.4–728.3) | 207.9 (207.4–208.9) |

Baselines (1 core, sequential): 3.14 = 778.3 (776.0–826.8); 3.14t = 941.8 (935.4–948.9).

### Strong scaling: speedup (efficiency)

| Workers | NumPy | Processes | Threads, GIL | Threads, no GIL |
|---|---|---|---|---|
| 1 | 10.1× (10.08) | 1.10× (1.10) | 0.99× (0.99) | 0.99× (0.99) |
| 2 | 20.1× (10.03) | 2.21× (1.10) | 0.96× (0.48) | 1.88× (0.94) |
| 4 | 40.5× (10.12) | 4.39× (1.10) | 1.07× (0.27) | 3.64× (0.91) |
| 8 | 76.8× (9.60) | 8.36× (1.04) | 1.08× (0.14) | 5.37× (0.67) |
| 16 | 156.3× (9.77) | 16.53× (1.03) | 1.08× (0.07) | 8.25× (0.52) |
| 32 | 303.3× (9.48) | 32.40× (1.01) | 1.08× (0.03) | 6.26× (0.20) |
| 64 | 469.2× (7.33) | 40.85× (0.64) | 1.08× (0.02) | 4.53× (0.07) |

Efficiency = Speedup ÷ workers. NumPy efficiency exceeds 1 because its single core implementation is already 10x faster than pure Python baseline.

Processes scale almost linearly up to 32 workers. At 64 workers, the speedup reached 40.9x, because additional workers share the 32 physical cores through hardware threading.

Threads with the GIL achieve approximately 1.1x, since only one thread per interpreter can execute Python bytecode at a time.

Without the GIL, execution time decreases until 16 threads, where speedup peaks at 8.3x, before increasing again. The Karp-Flatt fraction increases from 0.03 to 0.21. This suggests increasing parallel overhead, potentially caused by contention on shared interpreter state rather than a fixed serial fraction.

When running with NumPy, we’re able to vectorize the loop, which makes it 10× faster on a single core. NumPy continues to scale, 1.66s at 64 workers, although parallel efficiency decreases.

99.6% of execution time is spent in parallelisable simulate_chunk() function, suggesting serial factor of 0.4% and theoretical maximum speedup of 250x. Fitting the model t = a + b/p + cp to the 1–8 worker results predicts execution times within 1%, but becomes less accurate beyond 16 workers.

### Weak scaling: 2 M paths per worker, time in seconds, median (min–max)

| Workers | Paths | NumPy | Processes | Threads, no GIL |
|---|---|---|---|---|
| 1 | 2 M | 4.88 (4.88–4.91) | 49.5 (49.1–51.8) | 53.8 (53.3–54.5) |
| 2 | 4 M | 4.89 (4.87–4.92) | 51.3 (50.1–52.6) | 70.7 (70.6–70.9) |
| 4 | 8 M | 4.91 (4.91–4.93) | 51.6 (51.0–52.4) | 82.0 (81.1–82.9) |
| 8 | 16 M | 4.90 (4.89–4.92) | 50.7 (50.4–51.1) | 135.4 (132.9–136.4) |
| 16 | 32 M | 5.06 (5.03–5.14) | 58.8 (53.9–60.7) | 163.3 (163.0–166.7) |
| 32 | 64 M | 5.23 (5.11–5.26) | 68.4 (64.1–72.5) | 278.8 (271.8–289.7) |
| 64 | 128 M | 6.47 (6.46–6.49) | 95.9 (95.4–96.1) | 708.3 (695.2–720.5) |

NumPy shows the best weak scaling, while multiprocessing execution time increases moderately, partly due to shared-node load. Free-threaded execution time increases approximately 13-fold.

## 6. Technique and Practical Value

We also tested free-threaded Python 3.14t, which allows multiple threads to execute Python bytecode simultaneously. We ran the same threads.py on both interpreters. With the GIL it reached only 1.08×; without it, 8.3× at 16 threads, at the cost of a 21% slower single thread (942 s vs 778 s).

In the weak-scaling experiment (jobs 32264–32266, 2 million paths per worker), NumPy execution time remains nearly constant, increasing from 4.9 s to 6.5 s. Free-threaded execution takes 13× longer at 64 workers (708 s vs 54 s), potentially due to contention within the interpreter.

On a single core we can do the computation in ~77 seconds, which means that a laptop suffices to do a single Monte-Carlo integration. With 32 workers, we only need ~0.02 core-hours to achieve this, meaning a cluster would be economically viable only if we had to do this many times over. Threads with the GIL are the worst case: they spend ~12.8 core-hours for a < 1-minute speedup.

## 7. Limitations and Team Contributions

### Limitations

First, the price model, geometric Brownian motion, which assumes a normal distribution of returns and constant volatility, ignores crashes, so historical drift (2015-2026) may be optimistic. Second, the cluster node (julia) was shared and in certain runs heavily loaded, which added up to about 6% variation (usually under 2%). Third, every run used a single node type, so the scaling results may not carry over to other hardware. Finally, the NumPy version draws its random numbers differently, so its hit count differs from pure Python's, although both give 79.1%.

### Teamwork

We split the work into six roles: two lead developers (Clara: baseline, shared modules and threads; Angelo: processes, NumPy and free-threaded environment), tests and cluster runs (Hiroyuki), profiling and performance model (Eva), characterisation and report (Manuel), and technique experiments and slides (Ismail). Clara added a third correctness check: an independent reimplementation of the Monte Carlo in a notebook, which matched the project code exactly (79.10% ± 0.014%). Some of Clara's commits were made from her partner's laptop under the GitHub account ramongutierrezb1, and some were made by Claude Code in her sessions (author "Claude"); both are mapped in the repository's .mailmap and described in the README and the AI acknowledgement.
