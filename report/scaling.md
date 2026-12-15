## Scaling results and Amdahl analysis

All runs use 32 million paths. Speedup is measured against the sequential run of the same Python: 778 s with the GIL and 942 s on free-threaded 3.14t.

**Repetitions and variability.** Every configuration was repeated 5 times (8 for GIL threads); we report the median and min–max. Most ranges are within 2% of the median, and every run of a configuration gave the same hit count. Wider ranges match load on the shared node `julia` (load 260–440) or runs split across two nodes.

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

Efficiency = speedup ÷ workers; NumPy's exceeds 1 because its one-core run is already 10× faster.

**Processes** scale almost perfectly up to 32 workers (efficiency 1.01). At 64 they reach only 40.9×: the node has 32 physical cores, so the extra workers share them as hardware threads.

**Threads with the GIL** stay at 1.1×, because only one thread runs Python code at a time.

**Threads without the GIL** peak at 8.3× with 16 workers, then get slower. The Karp–Flatt fraction rises from 0.03 to 0.21, which points to overhead that grows with the number of threads (most likely contention on shared interpreter state), not to serial code.

**NumPy** is 10× faster on one core because it vectorises the per-step loop, and it scales on top of that. At 64 workers a run takes 1.7 s, so fixed costs lower efficiency.

**Amdahl.** cProfile puts 99.6% of the baseline's time in `simulate_chunk`, so the serial part is about 0.4% (a limit of roughly 250×). Fitting time = a + b/p + c·p to the 1–8 worker runs predicts them within 1%, but not beyond 16 workers, where hardware threads and contention dominate. The limits come from the hardware and the interpreter, not from serial code.

### Weak scaling: 2 M paths per worker, time in seconds, median (min–max)

| Workers | Paths | NumPy | Processes | Threads, no GIL |
|---|---|---|---|---|
| 1 | 2 M | 4.88 (4.88–4.91) | 49.5 (49.1–51.8) | 53.8 (53.3–54.5) |
| 2 | 4 M | 4.89 (4.87–4.92) | 51.3 (50.1–52.6) | 70.7 (70.6–70.9) |
| 4 | 8 M | 4.91 (4.91–4.93) | 51.6 (51.0–52.4) | 82.0 (81.1–82.9) |
| 8 | 16 M | 4.90 (4.89–4.92) | 50.7 (50.4–51.1) | 135.4 (132.9–136.4) |
| 16 | 32 M | 5.06 (5.03–5.14) | 58.8 (53.9–60.7) | 163.3 (163.0–166.7) |
| 32 | 64 M | 5.23 (5.11–5.26) |
