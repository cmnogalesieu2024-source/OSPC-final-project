## Additional technique: free-threaded Python (3.14t)

Python 3.14t is CPython without the Global Interpreter Lock (GIL), so threads run Python code on several cores at once. We ran the same threads.py on both interpreters. With the GIL, threads gave at most 1.08× (778 s sequential, about 720 s with 4 to 64 threads). Without it, they reached 8.3× at 16 workers, then slowed down (4.5× at 64), and the sequential run is 21% slower (942 s vs 778 s).

Weak scaling (2 million paths per worker, jobs 32264-32266) shows the same limit: NumPy stays almost flat (4.9 to 6.5 s from 1 to 64 workers), but free-threaded threads become 13× slower (54 to 708 s), most likely from contention inside one interpreter. So 3.14t beats GIL threads but loses to processes (24 s at 32 workers) and NumPy (2.6 s).

## Practical value

The sequential answer takes 13 minutes. NumPy answers in 77 s on one core, so a laptop is enough for one estimate; with 32 workers it takes 2.6 s for 0.02 core-hours. The cluster pays off when the estimate is rerun many times. GIL threads on 64 workers waste 12.8 core-hours to save under a minute.

*Drafted with Claude (Anthropic) from our scaling and cost results; checked against the CSVs. Prompts: write and shorten this section.*
