# 0459 · Count the nests in a stretch of real time

**Time span beat the main sound comparison at both sites.**
In a selection of recorded wild rook calls, a longer time
between the first start and last finish often revealed a
larger number of named nests. The observer sometimes
followed one nest through many calls. None of the tests
counts every bird in the colony.

[Plan](PLAN.md) · [A](results_a.json) · [B](results_b.json)
· Blocks in [A](blocks_a.json) and [B](blocks_b.json)
· [Artificial groups](../0449-counting-voices/) ·
[Grouping without names](../0466-next-few-calls/)

## Real order, selected examples

Partition the named calls chronologically by recording.
Take nonoverlapping blocks of 15 and discard any final
short group. Each block has 105 pairs of calls. Compare
their mean dissimilarity in the first 75 ms, using the
frozen rule of 0445. For two blocks of a single recording,
choose the one with higher dissimilarity as having more
distinct nest labels. Split ties, omit equal counts,
average equally by recording then site separately.

| Coverage | A | B |
|---|---:|---:|
| Blocks | 59 | 19 |
| Blocks with 1 / 2 / 3 / 4 / 5 labels | 18 / 22 / 17 / 1 / 1 | 1 / 6 / 8 / 4 / 0 |
| Median span, seconds | 532 | 483 |
| Minimum to maximum, seconds | 24–3,857 | 66–1,595 |
| Comparisons / recordings contributing | 102 / 11 | 58 / 2 |

| More of this predicts more nests | A | B |
|---|---:|---:|
| First 75 ms diversity | 70.4% | 65.3% |
| Fixed microphone 1 | 69.5% | 74.5% |
| Fixed microphone 2 | 64.6% | 65.1% |
| Untrained, first 75 ms | 73.8% | 74.2% |
| Full call | 72.2% | 68.7% |
| Untrained, full call | 72.6% | 77.6% |
| Differences in log duration | 78.0% | 54.2% |
| Differences in level | 79.6% | 65.4% |
| Elapsed time | 92.2% | 71.8% |
| Longest gap | 89.2% | 73.3% |

The primary score missed the 75% target in both. Where
sound and elapsed time disagreed, sound won 11 of 33 in A
and 8 of 21 in B, counting comparisons in nine and two
recordings. Restricting spans to less than twofold apart,
sound won 10 of 12 conflicts in five recordings and 8 of
13 in two. Across all such comparisons, 21 and 28, the
equal-recording sound scores were 72.6% and 56.3%, versus
41.7% and 37.5% from the time spans. These small subsets
reuse blocks. The clocks refer to annotation times, with
unidentified and unmarked events in the gaps.

## Other comparisons

* Exactly two versus three labels gave 68.2% and 62.5%
  (28 and 20 comparisons). One versus several gave 70.8%
  and 100% (69 and ten). The last ten used a single
  one-nest block. With all background windows available,
  the primary rule gave 68.9% and 66.0%, the unmarked
  75 ms before the call with a 100 ms guard gave 58.1%
  and 47.2% (80 and 47 comparisons).
* To measure concentration, predict fewer pairs from
  the same nest among the 105. This gave 68.7% and 54.6%.
  Restricting to equal numbers of distinct nests gave
  73.5% and 48.8% on 22 and 23 comparisons.
* Starting on the eighth call gave 67.7% and 58.3%.
  With eight calls per block from the beginning, 66.6%
  and 58.8%. With five, 64.1% and 71.5%. Elapsed time
  alone gave 96.3% and 97.0% on the five-call versions.

Run `python run.py` with 0449's inputs. The block tables
give zero-based file and start indices, multiplicities
sorted high to low, the number of same-nest pairs and
all measured distances.

**What changed.** Include elapsed time and the pattern of
annotation as baselines. Variety in a hand-picked set of
calls is a poor substitute for an independent count of
callers in a fixed interval.
