## Checking the results are correct

Before every experiment we ran our 12 tests (`tests/test_equivalence.py`) with `pytest` on both Pythons. They compare each parallel version with the sequential one, so if something broke we would know straight away.

**Same answer every time.** Workers finish in a random order, so we cut the 32 million paths into 1,000 fixed chunks and gave each chunk its own random numbers with `numpy.random.SeedSequence.spawn`. Whichever worker runs a chunk, it uses the same numbers. Each chunk counts its hits, and we add the counts in chunk order, so who finishes first makes no difference.

**Plain Python: an exact match.** Threads (with and without the GIL) and processes use the same generator as the sequential version, so the count had to be identical, not just close. All 136 plain-Python runs on the cluster (1 to 64 workers, jobs 32018–32023 and 32128–32131) gave exactly 25,312,315 hits.

**NumPy: within 4 standard errors.** NumPy draws its numbers in a different order, so we accept it within 4 standard errors. All 35 runs gave 25,312,188 hits, a gap of only 0.06 standard errors.

**Answers from outside our code.** With zero volatility the answer is worked out by hand; in `--terminal` mode a known formula gives the probability. One more test runs the chunks backwards and checks the count does not change.

*This section was written by Hiroyuki and shortened with Claude (claude.ai). The prompts used include: "Shorten my text casue its over word limit, thank you".*
