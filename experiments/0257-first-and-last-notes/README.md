# 0257 · Timing within identified crows

**The interval between call starts grew by 29 ms.** The gap accounts
for the change. 24 of the 30 birds had a positive average. This is
a check on earlier results with known callers and manually timed
sounds. It says nothing directly about whether another bird responds.

[Plan](PLAN.md) · [Results](results.json) · [Input audit](../0256-independent-sequences/README.md)
· [Wild recordings](../0260-cued-and-natural-timing/README.md)

## Opening and closing pairs

Take the 2,269 clean sequences of at least three calls from 363 files
on 182 days. First average within a bird and file, then over files
for each bird, then over birds. The first two starts averaged 786 ms
apart, the last two 815 ms. Intervals below resample 30 birds
20,000 times. They do not account for social dependence among birds.

| Final pair minus opening pair | Change in ms | 95% interval |
|---|---:|---:|
| Time between starts | +28.8 | −1.4 to +55.5 |
| Gap between the sounds | +33.4 | +6.6 to +55.4 |
| Length of the earlier sound in each pair | −4.6 | −22.1 to +12.6 |
| Length of last call versus first | −3.3 | −23.7 to +14.5 |

The second and third rows add up to the first. The last call's
duration cannot affect when it began. The planned one-sided sign
flip on mean interval change passed (p = .0287). The two-sided
bootstrap reaches slightly below zero. Leave one bird out and the
mean ranges from +22.4 to +38.5 ms. A sign count also favors slowing
(one-sided p = .00072). The file- and bird-balanced fraction of
sequences slowing was 73%, counting ties as half.

## Descriptive checks

* Mean change was +47.9 and +12.2 ms in the two populations. It was
  +39.1 ms in the 20 birds with at least 10 sequences. Equal weighting
  by group gave +44.3 ms and by day +35.3 ms. Requiring clean files
  throughout gave +20.2 ms. Carrion crows alone gave +19.8 ms.
* In 544 sequences with at least five calls, the final increase in
  interval exceeded the mean earlier increase by 32.1 ms (12.3 to
  53.1). This is different from the small estimate in 0145.
  We have not established a distinct terminal signal.
* For 380 consecutive pairs by the same bird in a file, both at
  least four calls long with 1–60 seconds between sequences, the
  mean intervals went from 607 to 672 ms then back to 623 ms.
  The next opening was faster than the preceding ending 83% of
  the time. Predicting that opening with the preceding opening
  saved 27.5 ms of absolute error on average. The advantage fell
  to 6.2 ms for gaps of at most 10 seconds. Other birds could have
  called during these pauses.

Run `run.py` after preparing 0256. `rhythm.py` computes the
decomposition and checks its identity for every sequence.

**What changed.** Carry a within-bird tendency to slow into forecasts
of endings. Compare against the bird's ordinary pace and allow for
large differences in coverage. A slowing trend alone cannot identify
a special final beat.
