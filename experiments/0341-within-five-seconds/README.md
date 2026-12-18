# 0341 · Keep the same birds active in the same five seconds

**The larger colony drives the evidence for timing within shared
activity.** In colony A the recorded mates made 358 close combinations
against 270 expected if each bird's series slid independently within
its five seconds. In B it was 38 against 38. These are the same birds
as [0340](../0340-social-timing/README.md).

[Analysis plan](PLAN.md) · [Results](results.json)

## What the clock shift tests

Divide each file into five-second blocks starting at zero, through the
last complete block covered by the labels. Count every pair of calls
from two different birds in the same block. Preserve the bird identities
and counts in each block. Move all of each bird's starts by a common
random amount, wrapping at the boundary. Different birds and blocks
get independent shifts. This retains each bird's rhythm on the circle.

Two independent uniform times in five seconds are within one second
of one another with probability 0.36. Subtract 0.36 times the number
of opportunities for each pair, then divide by the geometric mean of
their total calls. Compare mates with nonmates of the same sex as in
0340. This uses precise timing **given** the birds active in that block.
It cannot account for a shared trigger acting faster than five seconds.

| Quantity | A, 17 dates | B, 11 dates |
|---|---:|---:|
| Close starts between mates | 358/750 (47.7%) | 38/104 (36.5%) |
| Close starts between other birds | 821/2,565 (32.0%) | 191/640 (29.8%) |
| Mate blocks with any close starts, observed / mean shifted | 204 / 163.5 | 21 / 21.4 |
| Partner ranking after adjustment | 97.9% | 54.2% |
| Chance of at least that rank under shifts | .0001 | .4451 |
| Retain only blocks with two named callers and no other labels | 100% | 50% |
| Discard annotated social, nest and feeding contexts¹ | 85.6% | 41.7% |
| Keep only calls with neither event nor comment | 85.6% | 66.7% |
| Require apparent solitary context¹ | 59.9% | 37.5% |
| Include all named units, even song | 94.4% | 62.5% |
| Move block starts 2.5 seconds | 91.7% | 75.0% |
| Three seconds per block | 73.6% | 54.2% |
| Ten seconds | 100% | 75.0% |

¹ The context shorthand has no verified key. Exclusions use the literal
patterns in [phase.py](phase.py). The restricted tests change the birds,
behaviours and opportunities represented. A missing note is not evidence
of being alone. Only 60 opportunities remain in B's apparent solitary
subset.

The pooled ranking was **87.0%**. Nine of 9,999 random shifts reached
it (p = .001 with one added). A supplies 12 of 16 focal birds. All nine
links in A and all 17 dates contributed a higher fraction of mate
coincidences than 36%. For the smaller colony the last date alone
provided 71 of 104 mate opportunities. Removing it reduced the original
unadjusted partner ranking from 100% to **50%**. In A the corresponding
leave-one-date-out range was 93.1–96.5%. Treat B as fragile.

Close starts can overlap. In the full 0340 comparison, 40 of 398 mate
combinations in A overlapped and 313 began within 500 ms after the
previous call ended. In B these counts were 4 and 43 out of 49.
The scarcity of almost simultaneous named calls among nonmates could
reflect an observer marking those calls as a chorus. The clock shift
also removes any colony-wide preference for alternating calls.

## A narrower graph test

Retain which rooks were paired, holding unpaired birds out of the shuffle
and keeping sex, colony and partner-group structure fixed. 96 of
3,628,800 equally weighted label permutations attained 0340's
unadjusted 97.4% rank. Some permutations produce identical graphs.
Within the smaller set of directed links with any alternative at
least as active with the focal bird at 2–12 s, the raw short-lag
count won 68.1% in A (12 links) and 100% in B (two links).
These checks do not match fine-scale distance, context or annotation.

## Reproduce

Use the 0340 inputs. Run `pipelines/representation/.venv-birdnet/bin/python experiments/0341-within-five-seconds/run.py`.
The toy tests verify block boundaries, exclusion of unknown birds,
the analytic expectation under rotations and one vote per pair per
block. Date rows in the results are in chronological order. Link
indices refer to the sorted roster for that colony.

**What changed.** Keep the first-second result as a way to find a
candidate relationship. Evidence for finer timing than shared
activity is strong in A, weak in B. We still need individual source
checks and a separate test of timing at known distances.
