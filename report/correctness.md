## Checking the results are correct

Before every experiment we ran our tests (`tests/test_equivalence.py`, 12 of them) with `pytest` on both Python versions. They compare each faster version of the code against the normal version that does one path at a time, so if something broke we would know straight away.

**Getting the same answer every time.** The hard part with running things in parallel is that workers finish in a random order. To fix that we cut the 32 million paths into 1,000 chunks and these chunks are always the same. We gave each chunk its own random numbers using `numpy.random.SeedSequence.spawn`, which means it doesnt matter which worker picks up a chunk, it will still use the same numbers. Every chunk just counts how many paths hit the threshold. At the end we add the counts up in chunk order, so who finished first makes no difference.

**Plain Python: an exact match.** For threads (GIL on and GIL off) and processes we used the same random number generator as the normal version. So we weren't happy with "close", the hit count had to be exactly the same. It was. We did 136 plain Python runs on the cluster, with 1 up to 64 workers, covering the one-at-a-time version, threads on 3.14 and 3.14t, and processes (jobs 32018–32023 and 32128–32131). Every single one gave 25,312,315 hits.

**NumPy: close enough.** NumPy is different because it pulls its random numbers in a different order, so an exact match was never going to happen. Instead we let it pass if it was within 4 standard errors, which is a way of measuring how much the result moves around just from luck. It came back with 25,312,188 hits in all 35 runs (p = 0.791006, compared to 0.791010). Thats a gap of 0.06 standard errors, so basically nothing.

**Answers that dont come from our code.** We also wanted to test against something outside our own program. With volatility set to zero there is no randomness at all, so we worked out the answer by hand and checked the code got it. In `--terminal` mode there is a known formula for the probability, and the simulation has to be within 4 standard errors of it. Last, one test runs the chunks backwards to make sure the count still comes out the same.
