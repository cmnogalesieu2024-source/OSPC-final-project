## Limitations and teamwork 

### Limitations:
First, the price model geometric Brownian motion, which assumes a normal distribution of returns and 
constant volatility, ignores crashes, so historical drift (2015-2026) may be optimistic. Second, the 
cluster node (julia) was shared and in certain runs heavily loaded, which added roughly 10% variation 
between timing runs. Third, every run used a single node type, so the scaling results may not carry 
over to other hardware. Finally, the NumPy version draws its random numbers differently, so its hit 
count differs from pure Python's counter, although both give 79.1%. 

### Teamwork:  
We split the work into six roles: two lead developers (Clara: baseline, shared modules and threads; 
Angelo: processes, NumPy and free-threaded environment), tests and cluster runs (Hiroyuki), profiling
and performance model (Eva), characterisation and report (Manuel), and technique experiments and slides
(Ismail). Clara added a third correctness check, and an independent reimplementation of the Monte Carlo 
in a notebook, which matched the project code exactly (79.10% +- 0.014%) 
