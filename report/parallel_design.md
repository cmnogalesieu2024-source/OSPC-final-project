## Parallel design and its justification

Each unit of work is a chunk of 32,000 price paths, each a pure-Python loop over up to 252 trading days. The run is CPU-bound (99% CPU, 29 MB) and spends 99.6% of its time in `simulate_chunk`, so nearly all of it can be split across cores. All plain-Python versions run the same model on the same 1,000 chunks, so only the way chunks are run changes, and every run gives the identical hit count.

**Processes** give each worker its own interpreter and GIL; the cost is starting workers, since each returns just one hit count. **Threads** stay serial on 3.14 (GIL); on 3.14t they reach 8.2× at 16 workers, then slow down. **NumPy** replaces the loop with compiled array operations (10× faster on one core) over a process pool.

With 100 chunks, 32 workers need four rounds, so the run is 24% slower (load balance predicts 25%); from 1,000 chunks up, the difference is under 1%. Free-threaded threads stay near 138 s at any chunk count, so load balance is not their limit. `OMP_NUM_THREADS=1` stops NumPy oversubscribing the cores.

*This section was written by Angelo with help from Claude (claude.ai). The prompts used include: "guide me step by step to write my report section on parallel design and its justification in my own words: ask me to explain each point first, then help me tighten it".*
