## Additional technique: free-threaded Python (3.14t)

Python 3.14t is a build of CPython without the Global Interpreter Lock (GIL), so threads can run Python code on several cores at the same time. We ran the same threads.py on both interpreters. With the GIL, threads gave no real speedup: 778 s for the sequential run against about 720 s from 4 to 64 threads. Without the GIL, threads reached 114 s at 16 workers, a speedup of 8.2 against the 3.14t sequential run, then got slower again (150 s at 32, 208 s at 64). Removing the GIL also costs something on one thread: the 3.14t sequential run is 21% slower (942 s against 778 s).

Weak scaling (2 million paths per worker, jobs 32264-32266) shows the same limit. NumPy stays almost flat (4.9 s to 6.5 s from 1 to 64 workers) and processes stay flat up to 8 workers (49.5 s to 50.7 s), but free-threaded threads get 13 times slower (54 s to 708 s). All threads share one interpreter, so they probably compete for shared objects, reference counts and memory, which processes don't. We did not measure this directly. So 3.14t beats GIL threads but loses to processes and NumPy.

## Practical value

The sequential answer takes 13 minutes and 0.22 core-hours. NumPy on one core takes 77 s, so a laptop is enough for one estimate. On the cluster, NumPy with 32 workers answers in 2.6 s for 0.02 core-hours. The cluster is worth it when a risk desk reruns the estimate for many assets or thresholds. GIL threads at 64 workers waste 12.8 core-hours to save less than a minute.

*This section was drafted with Claude (Anthropic) and checked by Ismail against the result CSVs. The prompts used include: write the report section on the free-threading technique and its practical value from our strong-scaling, weak-scaling and cost results.*
