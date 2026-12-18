# 0449 · Can acoustic diversity reveal the larger group?

**Five voices versus one worked well in two species. Five
versus three was much harder.** This is a choice between two
artificial samples of 15 different calls. There was no
playback to birds. All measurements come from other call
types than those in the [0448](../0448-same-number-of-calls/)
scolding experiment which motivated these comparisons.

[Plan](PLAN.md) · [Results](results.json) ·
[Jackdaws](contact.json) · Wild rooks [A](a.json) and [B](b.json)
· [One group at a time](../0458-three-or-five/) ·
[Recorded order](../0459-natural-groups/)

## Same number of calls, different number of birds

Take a single bird with at least 15 recorded examples. Use
15 of those, five from each of three birds, then three from
each of five. Nest birds and examples, so the third set
shares three examples with the first and nine with the second.
Resample 1,000 times per eligible focal bird within recording
group or date. Every other eligible bird has five or more
examples. Give equal weight to draws within focal bird, focal
birds within date, dates within colony and colonies within
species. An individual can appear on multiple dates.

| Source | Qualified groups | Calls of eligible birds | Focal bird and group combinations |
|---|---:|---:|---:|
| Harmonic jackdaw contact calls, T5 and T6 | 2 | 301 | 8 |
| Wild rook nest calls, A | 4 | 440 | 8 |
| Wild rook nest calls, B | 2 | 289 | 8 |

Score the 105 pairs of calls using the first 75 ms from
each and [0445's](../0445-follow-the-voice/) signed weights
on absolute sound differences, trained on other captive
rooks. The higher mean dissimilarity wins, ties half.
Strict order requires both steps to increase.

| Source | 5 vs 1 | 3 vs 1 | 5 vs 3 | Strict 5 > 3 > 1 |
|---|---:|---:|---:|---:|
| Jackdaws | 95.8% | 86.5% | 53.7% | 41.9% |
| Wild A | 96.2% | 93.5% | 69.9% | 64.6% |
| Wild B | 96.2% | 92.0% | 63.5% | 56.5% |
| Wild, equal sites | 96.2% | 92.7% | 66.7% | 60.5% |

The aim was ≥75% and ≥60% on the five-voice comparisons
in each species, both above duration. The rook test passed.
The jackdaw test missed on five versus three. The group
results include split halves to check resampling noise.
The examples are reused and 1,000 draws give no estimate
of variation among independent flocks.

## Many ways to tell the sets apart

| Rule | Jackdaws 5 vs 1 | 5 vs 3 | Rooks 5 vs 1 | 5 vs 3 |
|---|---:|---:|---:|---:|
| Duration | 89.3% | 64.4% | 89.1% | 59.1% |
| Received level | 76.7% | 57.0% | 92.9% | 60.1% |
| Untrained, first 75 ms | 95.2% | 64.1% | 97.5% | 70.0% |
| Learned, full | 88.4% | 67.8% | 99.0% | 73.1% |
| Untrained, full | 90.2% | 70.9% | 99.7% | 75.6% |
| Nearest other call, first 75 ms | 84.3% | 75.3% | 93.0% | 72.2% |
| Main method, independent sets | 95.6% | 58.6% | 95.3% | 60.1% |

For the nearest rule, average the nearest distance to
another member of the set for each of the 15 calls. More
voices means fewer examples from the same bird. Independent
sets need not include the same focal. Whole-call untrained
distance uses standardized features from the training
colonies with equal weighting within each block.

For rooks, using a fixed first microphone gave 95.3% and
63.9%, a fixed second 95.3% and 63.6%. With all 15 calls
within a single recording the main rule gave 95.7% and
64.7%. Requiring an unmarked pre-onset control for every
call left only two dates per colony. On those draws the
first 75 ms gave 93.4% and 64.6%, background alone 70.3%
and 54.8%. Even the background can reveal differences
in recording time and location.

Run `python run.py` after 0430, 0445 and 0450 in the
representation environment.

**What changed.** The five-versus-one result could come
from sensitivity to variety or number of repeats. Require
a test against intermediate counts and in naturally ordered
recordings before using these scores to count callers.
