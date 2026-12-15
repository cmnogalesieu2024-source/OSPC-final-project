# Removing the GIL: Measuring Python's Parallel Performance

## 1. Question and Data:

The Global Interpreter Lock (GIL) in standard CPython prevents multiple native threads from executing Python bytecode at the same time. However, this may negatively impact performance in CPU-bound tasks, such as Monte-Carlo financial simulations. We investigate the performance impact of disabling the GIL when estimating the probability of Alphabet's (GOOGL) share price rising by more than 30% or falling by more than 20% at any given point during 2027.
We calibrate a geometric Brownian motion model using historical daily log returns, with prices stored in data/googl.csv and parameters in data/params.json.

The experiment simulates 32 million price paths divided into 1,000 chunks, stopping each path when either threshold is reached or the simulation period ends, estimating a 79.1% probability of crossing either threshold.

## 2. Workload Characterization, Baseline and Profiling:

The workload was characterized using strace, /usr/bin/time -v and cProfile on the HPC cluster (Slurm job 32278).
We measured 24.91 seconds of execution time, 99% single-core CPU utilization, 28 MB of peak memory usage, 24.71 seconds of user CPU time and 0.02 seconds of system CPU time.
strace reported 2,357 system calls, with a total measured duration of 0.0047 s.

Using cProfile, approximately 117 million function calls were recorded across the program. The function simulate_chunk() took 25.28 seconds of cumulative execution time, with 20.37 seconds spent in random.gauss() and its subcalls.

For the strong-scaling experiment, the median sequential computation time was 778 seconds using CPython 3.14 and 942 seconds using free-threaded CPython 3.14t.

Since simulate_chunk() accounts for 99.6% of profiled execution time and random.gauss() accounts for 80.6% of its cumulative time, the workload is CPU-bound and suitable for studying the performance impact of removing the GIL. 

## 3. Parallel Design

In this example we have a unit of work which is to simulate a chunk of 32,000 price paths (where each price path is a pure Python loop which runs up to 252 times). All Python implementations simulate the same 1,000 chunks and return the same hit count.

Use processes instead of threads since processes do not share the GIL and can run in parallel, process creation is relatively expensive. With the GIL disabled, multiple threads can execute Python bytecode in parallel. Using 16 threads is 8.2 times faster than using a single thread (slowdown at more than 16 threads), use a pool of processes to use optimized compiled NumPy C code for iteration over 32,000 price paths, one core execution is 10 times faster than Python iteration.

Using 100 chunks, multiprocessing is approximately 24% slower than with 1,000 chunks consistent with the predicted 25% load imbalance penalty. Increasing the number of chunks to 1,000 or more improves performance by less than 1%. Free-threaded execution remains 138s regardless of the amount of chunks, which shows load imbalance is not the main bottleneck.

## 4. Correctness

 Before each run, we executed 12 tests (tests/test_equivalency.py) using pytest to compare parallel and sequential results on both Python versions.

For reproducibility, we divided 32 million paths into 1,000 chunks, generating random number streams using: numpy.random.SeedSequence.spawn. Each chunk uses its assigned stream, and hit counts are summed in chunk order, independently or completion order.

All pure-Python implementations use the same random number generation method as the sequential implementation. All 136 pure-Python runs across 1 to 64 workers (Slurm jobs 32018–32023 and 32128–32131) produced exactly 25,312,315 hits.

As NumPy uses a different random number generator, we accept results within four standard errors of the result. All 35 NumPy runs produced 25,312,188 hits, a difference of only 0.06 standard errors.

We also include a few tests that can be only triggered from the command line, for which the results can be known outside of our code. Zero volatility case can be calculated manually, while terminal mode is validated against a known closed form expression. And we also have a test that reverses the order of chunks and verifies that the result is the same.

## 5. Scaling Results

Each strong scailing experiment simulates 32 million paths. Speedup is measured against the sequential execution time of the corresponding interpreter. Sequential execution takes 778s with the GIL, and 942s without it.

Each configuration was repeated 5 times (eight for GIL threads), reporting min-max and median execution times. Hit counts were identical across each configuration. Wider variations coincide with high load on the shared node julia (260–440) or configurations spanning two nodes.

### Strong scaling: time in seconds, median (min–max)

| Workers | NumPy | Processes | Threads, GIL (3.14) | Threads, no GIL (3.14t) |
|---:|---:|---:|---:|---:|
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
|---:|---:|---:|---:|---:|
| 1 | 10.1× (10.08) | 1.10× (1.10) | 0.99× (0.99) | 0.99× (0.99) |
| 2 | 20.1× (10.03) | 2.21× (1.10) | 0.96× (0.48) | 1.88× (0.94) |
| 4 | 40.5× (10.12) | 4.39× (1.10) | 1.07× (0.27) | 3.64× (0.91) |
| 8 | 76.8× (9.60) | 8.36× (1.04) | 1.08× (0.14) | 5.37× (0.67) |
| 16 | 156.3× (9.77) | 16.53× (1.03) | 1.08× (0.07) | 8.25× (0.52) |
| 32 | 303.3× (9.48) | 32.40× (1.01) | 1.08× (0.03) | 6.26× (0.20) |
| 64 | 469.2× (7.33) | 40.85× (0.64) | 1.08× (0.02) | 4.53× (0.07) |

Efficiency = Speedup ÷ workers. NumPy efficiency exceeds 1 because its single core implementation is already 10x faster than pure Python baseline

Processes scale almost linearly up to 32 workers. At 64 workers, the speedup reached 40.9x, because additional workers share the 32 physical cores through hardware threading.

Threads with the GIL achieve approximately 1.1x, since only one thread per interpreter can execute Python bytecode at a time. 

Without the GIL, execution time deceases until 16 threads, where speedup peaks at 8.3x, before increasing again. The Karp-Flatt fraction increases from 0.03 to 0.21. This suggests increasing parallel overhead, potentially caused by contention on shared interpreter state rather than a fixed serial factors.

When running with NumPy, we’re able to vectorize the loop, which makes it 10× faster on a single core. NumPy continues to scale, 1.2s at 64 workers, although parallel efficiency decreases.  

99.6% of execution time is spent in parallelisable simulate_chunk() function, suggesting serial factor of 0.4% and theoretical maximum speedup of 250x. Fitting the model t = a + b/p + cp to the 1–8 worker results predicts execution times within 1%, but becomes less accurate beyond 16 workers.

### Weak scaling: 2 M paths per worker, time in seconds, median (min–max)

| Workers | Paths | NumPy | Processes | Threads, no GIL |
|---:|---:|---:|---:|---:|
| 1 | 2 M | 4.88 (4.88–4.91) | 49.5 (49.1–51.8) | 53.8 (53.3–54.5) |
| 2 | 4 M | 4.89 (4.87–4.92) | 51.3 (50.1–52.6) | 70.7 (70.6–70.9) |
| 4 | 8 M | 4.91 (4.91–4.93) | 51.6 (51.0–52.4) | 82.0 (81.1–82.9) |
| 8 | 16 M | 4.90 (4.89–4.92) | 50.7 (50.4–51.1) | 135.4 (132.9–136.4) |
| 16 | 32 M | 5.06 (5.03–5.14) | 58.8 (53.9–60.7) | 163.3 (163.0–166.7) |
| 32 | 64 M | 5.23 (5.11–5.26) | 68.4 (64.1–72.5) | 278.8 (271.8–289.7) |
| 64 | 128 M | 6.47 (6.46–6.49) | 95.9 (95.4–96.1) | 708.3 (695.2–720.5) |

NumPy shows the best weak scaling, while multiprocessing execution time increases moderately, partly due to shared-node load. Free-threaded execution time increases approximately 13-fold.

## 6. Technique and Practical Value

We also tested free-threaded Python 3.14t, which allows multiple threads to execute Python bytecode simultaneously. We ran the same threads.py on both interpreters. With the GIL enabled, maximum speedup was 1.08x, reducing execution time from 778s to 720s. Without the GIL, speedup reached 8.3x at 16 threads before decreasing to 4.5x at 64 threads. Free-threaded sequential execution was 21% slower (942 s vs 778 s).

In the weak-scaling experiment (jobs 32264–32266, 2 million paths per worker), NumPy execution time remains nearly constant, increasing from 4.9 s to 6.5 s. OFree-threaded execution takes 13× longer at 64 workers (708 s vs 54 s), potentially due to contention within the interpreter.

In particular, on a single core we can do the computation in ~2 minutes which means that a laptop suffices to do a single Monte-Carlo integration. With 32 workers, we only need ~0.02 core-hours to achieve this, meaning a cluster would be economically viable only if we had to do this many times over. Not very good for threads with the GIL, we spend ~12.8 core-hours for a < 1-minute speedup.

## 7. Limitations and Team Contributions

### Limitations

First, the price model geometric Brownian motion, which assumes a normal distribution of returns and constant volatility, ignores crashes, so historical drift (2015-2026) may be optimistic. Second, the cluster node (julia) was shared and in certain runs heavily loaded, which added roughly 10% variation between timing runs. Third, every run used a single node type, so the scaling results may not carry over to other hardware. Finally, the NumPy version draws its random numbers differently, so its hit count differs from pure Python's counter, although both give 79.1%.

### Teamwork:

We split the work into six roles: two lead developers (Clara: baseline, shared modules and threads; Angelo: processes, NumPy and free-threaded environment), tests and cluster runs (Hiroyuki), profiling and performance model (Eva), characterisation and report (Manuel), and technique experiments and slides (Ismail). Clara added a third correctness check, and an independent reimplementation of the Monte Carlo in a notebook, which matched the project code exactly (79.10% +- 0.014%)
