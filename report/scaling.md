## Scaling results and Amdahl analysis

All runs use 32 million paths on the cluster, repeated 5 times per configuration (8 for GIL threads); we report medians, with min–max in `results/plots/strong_summary.csv`. Speedup is measured against the sequential baseline of the same Python: 778 s with the GIL and 942 s on free-threaded 3.14t (21% slower on one core).

| Version | 1 worker | 8 workers | 32 workers | 64 workers |
| --- | --- | --- | --- | --- |
| Processes | 1.1× | 8.4× | 32.4× | 40.9× |
| Threads, no GIL (3.14t) | 1.0× | 5.4× | 6.3× | 4.5× |
| Threads, GIL | 1.0× | 1.1× | 1.1× | 1.1× |
| NumPy | 10.1× | 77× | 303× | 469× |

**Processes** scale almost perfectly up to 32 workers (efficiency 1.01). At 64 workers they reach only 40.9×: the job has 32 physical cores, so the extra 32 workers run on the second hardware thread of each core and share its execution units.

**Threads with the GIL** never get faster than 1.1×: only one thread runs Python code at a time, so the work is serial whatever the number of threads. This is the negative result we predicted.

**Threads without the GIL** speed up to 8.3× at 16 workers, then get *slower* at 32 and 64. The Karp–Flatt fraction rises from 0.03 to 0.21 as workers are added, which points to overhead that grows with the number of threads, most likely contention on shared interpreter state, rather than a fixed serial part.

**NumPy** is already 10× faster on one core because it replaces the per-step Python loop with vectorised operations, and it then scales on top of that. At 64 workers each run lasts only 1.7 s, so fixed costs weigh more and efficiency falls.

**Amdahl.** Profiling the baseline (cProfile) puts 99.6% of the time in `simulate_chunk`, which runs independently per chunk; the serial part (imports, setup, summing) is about 0.4%, an Amdahl limit of roughly 250×. Fitting time = serial + parallel/workers + overhead×workers to the 1–8 worker runs agrees: the serial term is about zero for processes and NumPy, and about 100% for GIL threads. The fit predicts 1–8 workers within 1%, but not beyond 16 workers, where the limits are hardware threads and contention, which the model does not include. So the measured limits come from the hardware and the interpreter, not from serial code.

**Weak scaling** confirms this: with 2 million paths per worker, NumPy stays almost flat (4.9 s → 6.5 s from 1 to 64 workers), processes grow moderately (49.5 s → 95.9 s), and free-threaded threads grow 13-fold (53.8 s → 708 s).

Figures: `results/plots/strong_time.png`, `strong_speedup.png`, `strong_efficiency.png`, `weak_scaling.png`.

*This section was first drafted by Claude (claude.ai) from the results CSVs and checked by me (Eva) against `analysis/fit_model.py` and the summary tables. The prompts used: "clara just, completed her part, verify and then give me steps for my next instructions".*
