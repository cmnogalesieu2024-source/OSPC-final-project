1. Research Question and Data:
The Global Interpreter Lock (GIL) in Python prevents multiple native threads from executing Python bytecode at the same time. 
Its purpose is to synchronize access to Python’s internal state. However, this may negatively impact performance in CPU-bound tasks, 
such as Monte-Carlo financial simulations. In this project we’ll investigate the effect of disabling the GIL on performance and whether
that improves our ability to simulate Alphabet’s (GOOGL) stock price and calculate the probability of its share price rising by more than
30% or falling by more than 20% at any point during 2027.

To estimate future probabilities, we fit a geometric Brownian motion to historical price paths for Alphabet (GOOGL) and store these 
historical prices in data/googl.csv. After estimation, we save the model parameters in data/params.json

One last experiment runs 32 million price paths divided into 1,000 chunks one day at a time until either of the thresholds is hit or 
the end of the simulation period is reached, and finds that there’s about a 79.1% chance of crossing either threshold.


2. Workload Characterization, Baseline and Profiling:
To get a first impression on what the workload looks like, three different tools were used: strace, /usr/bin/time -v and cProfile. 
These measurements were performed while running job 32278 on the HPC cluster using Slurm.

We measured an execution time of 24.91 seconds, with 99% utilization of a single CPU core. We measured 28 MB of RAM at maximum. 
We measured 24.71 seconds of user CPU time and 0.02 seconds of system CPU time.

strace reported 2,357 system calls, with a total measured duration of 0.0047 s, indicating that the program spends most of its time 
doing computation and very little time executing system calls.

Using cProfile, approximately 117 million function calls were recorded across the program. The function simulate_chunk() took 25.28 
seconds of cumulative execution time, with 20.37 seconds spent in random.gauss() and its subcalls. Thus the majority of the time taken 
by simulate_chunk() is spent calling random.gauss().

For the strong-scaling experiment, the median computation time was 778 seconds using CPython 3.14 and 942 seconds using free-threaded 
CPython 3.14t. We will compare our parallelization results to these numbers below.

In conclusion, since the simulate_chunk() function accounts for almost all of the profiled execution time (99.6%), and within 
simulate_chunk(), random.gauss() accounts for approximately 80.6% of the cumulative execution time, the program is CPU-bound. 
As such, it makes for a good candidate to study how performance is impacted by the GIL as well as benefits of running Python code 
in other ways.

AI Usage Declaration: ChatGPT (OpenAI) was used to review my report section after I provided my own draft. It helped identify potential
technical inaccuracies, check numerical calculations and suggest possible improvements. The prompts focused on identifying inaccuracies
and correcting specific sentences while preserving my original writing style. ChatGPT also provided revised versions incorporating 
these corrections.
