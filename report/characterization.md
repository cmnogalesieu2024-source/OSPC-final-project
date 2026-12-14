1. Research Question and Data:
The Global Interpreter Lock (GIL) in standard CPython prevents multiple native threads from executing Python bytecode at the same time. 
 However, this may negatively impact performance in CPU-bound tasks, such as Monte-Carlo financial simulations. We investigate the performance impact of disabling the GIL when estimating the probability of Alphabet's (GOOGL) share price rising by more than 30% or falling by more than 20% at any given point during 2027.

We calibrate a geometric Brownian motion model using historical daily log returns, with prices stored in data/googl.csv and parameters in data/params.json.

The experiment simulates 32 million price paths divided into 1,000 chunks, stopping each path when either threshold is reached or the simulation period ends, estimating a 79.1% probability of crossing either threshold.


2. Workload Characterization, Baseline and Profiling:
The workload was characterized using strace, /usr/bin/time -v and cProfile on the HPC cluster (Slurm job 32278).

We measured 24.91 seconds of execution time, 99% single-core CPU utilization, 28 MB of peak memory usage, 24.71 seconds of user CPU time and 0.02 seconds of system CPU time.

strace reported 2,357 system calls, with a total measured duration of 0.0047 s.

Using cProfile, approximately 117 million function calls were recorded across the program. The function simulate_chunk() took 25.28 
seconds of cumulative execution time, with 20.37 seconds spent in random.gauss() and its subcalls.

For the strong-scaling experiment, the median sequential computation time was 778 seconds using CPython 3.14 and 942 seconds using free-threaded CPython 3.14t. 

Since simulate_chunk() accounts for 99.6% of profiled execution time and random.gauss() accounts for 80.6% of its cumulative time, the workload is CPU-bound and suitable for studying the performance impact of removing the GIL.

AI Usage Declaration: ChatGPT (OpenAI) was used to review my report section after I provided my own draft. It helped identify potential
technical inaccuracies, check numerical calculations and suggest possible improvements. The prompts focused on identifying inaccuracies
and correcting specific sentences while preserving my original writing style. ChatGPT also provided revised versions incorporating 
these corrections.
