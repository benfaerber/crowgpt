# 0463 · Does a seet cancel out one alarm note?

**Six out of 21 wild fairy-wrens fled in either condition.
Only three fled in both.** Averages make two notes after
a seet look much like one note after a parrot call. The
individual decisions and the six-point behavioral scale
make that analogy less convincing.

[Plan](PLAN.md) · [Results](results.json) ·
[Vigilance before the alarm](../0460-before-the-alarm/) ·
[When flight begins](../0462-when-the-note-returns/)

## The four observations per listener

Match the 21 listeners present in both experiments. Each
heard the control and seet in separate trials, each followed
five seconds later by the aerial alarm. The periods and
exemplars differed between experiments.

| Alarm | First call | Fled | Fled to cover | Mean reaction (0–5) |
|---|---|---:|---:|---:|
| Two elements | Control | 19 | 12 | 4.38 |
| Two elements | Seet | 6 | 2 | 2.62 |
| One element | Control | 6 | 3 | 2.24 |
| One element | Seet | 2 | 1 | 2.10 |

For the middle two rows the expected overlap, assuming
independent subsets with these totals, is 1.71 birds.
The probability of three or more is .198. Three birds
flew in the two-element trial alone, three in the
one-element trial alone and 12 in neither. **None** of the
two and three birds going to cover in these two conditions
overlapped. In 12 listeners the ordinal response was higher
to two elements after seet, four lower, five tied. The
scale orders no response, glance, scan, other flight,
flight to perch and flight to cover. Differences and means
assume equal steps, which is debatable.

| Fled on these trials, in table order | Birds |
|---|---:|
| 0000 | 2 |
| 1000 | 9 |
| 1001 | 1 |
| 1010 | 3 |
| 1100 | 2 |
| 1101 | 1 |
| 1110 | 3 |

All nine other patterns had zero observations. See results
for all 16 cells for both binary outcomes and the full
six-by-six reaction table.

## Size of the difference

Subtract the response after seet from that after the control.
Compare that difference for two elements with the one for
one element. Flip signs together by territory, taking
direction alone for each listener and averaging equally
across territories. These one-sided checks follow the
observations in 0460.

| Measure | Larger with two | Smaller | Tied | Tail / 16,384 |
|---|---:|---:|---:|---:|
| Flight | 11 | 3 | 7 | 272 |
| Flight to cover | 9 | 1 | 11 | 64 |
| Reaction | 13 | 4 | 4 | 224 |

For flight, the difference of differences on the probability
scale was **42.9 percentage points**. It was 38.1 using
field codes, 44.4 dropping date/order anomalies, 33.3 for
the nine birds tested on one day within each experiment,
43.8 for the 16 with matching trial order, 40.0 for the
five with different orders and 50.0 for the 16 with matching
offspring status. Across all 30 birds per study it was 36.7.
Among just the nine **different** birds in each, it was 22.2,
and zero for flight to cover. These tests share trials.
The low baseline for one element limits how far it can fall.
The two alarm types were not randomly interleaved, so this
doesn't isolate an interaction with number of elements.

## How soon could we see a difference?

The two-element experiment includes the first frame of
flight for all 36 flights, within 60 trials. These windows
follow inspection of the histograms. Use all 30 listeners,
including those that stayed put.

| Time from alarm | Control | Seet | Control only | Seet only |
|---|---:|---:|---:|---:|
| Through 140 ms | 17 | 6 | 15 | 4 |
| 170–310 ms | 6 | 3 | 6 | 3 |
| Through 500 ms | 25 | 10 | 16 | 1 |
| All | 26 | 10 | 17 | 1 |

The early difference is already 11 of the eventual 16
net flights. Adding the fraction of time scanning in the
preceding five seconds to order and first call in a
logistic model barely changed squared probability error
for the early cutoff (.2292 to .2300, holding out whole
territories). No comparable flight times in the one-element
experiment. Run `python run.py` with 0460's local inputs.

**What changed.** Keep both calls and the listener in the
analysis. The two middle conditions do not give us a reliable
substitution rule for an individual bird.
