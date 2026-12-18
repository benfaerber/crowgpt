# 0445 · Which of two unfamiliar voices did we just hear?

**The model missed the American crow target.** For juvenile
begging calls recorded on different days within the same sex
and territory, the rule picked the right bird **60.7%** of
the time. A perfect score in one territory with just one
qualifying bird drove that result. The other three territories
averaged 47.7%. The [plan](PLAN.md) required at least 65%.

## Learn what tends to be different between two birds

The training population consists of 6,816 calls from two captive
rook colonies in [0343](../0343-voice-check/). Pick a query
from a later date, one earlier example of the same bird and
one of another bird of the same sex from the same earlier day.
Sample 384 such combinations per eligible focal bird. Give
each date pair and each rival the same chance for that bird.
There were 14 focal birds from A and seven from B.

Use an absolute difference per feature for both comparisons.
Center and scale on the training calls, bound at five standard
deviations and divide each block by the square root of its
width. Logistic regression learns which **differences of
differences** favor the true match. Include both orderings.
No intercept. With each colony in turn as a validation set,
select C = .01, scoring 66.9% from A to B and 64.7% from B
to A. Refit on the pooled data and freeze
[the fit and weight checksum](fit.json). 469 of 1,504 weights
are negative, so the weighted score is not a metric. A
simpler comparison adds the mean absolute standardized
difference in each block before the width correction.

## Transfer without fitting any of the new identities

Use all triples of one query and two reference examples on
the specified dates. Average over all file combinations, then
rivals, date pairs and birds. For the American crow comparisons
give territories equal final weight. Verify unique hashes.
These numbers measure a closed two-way choice. We are
told there is a match in the reference data.

| Query | Birds | Unique queries | Triples | Frozen rule | Simple | Length | Level |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Juvenile American crows](juvenile.json) | 8 | 65 | 1,364 | 60.7% | 53.9% | 38.8% | 42.9% |
| [Adult American crows](adult.json) | 6 | 23 | 417 | 52.7% | 50.7% | 43.0% | 41.1% |
| [Jackdaws](jackdaw.json) | 6 | 125 | 320,234 | 67.9% | 66.2% | 69.8% | 55.7% |
| [Wild rook A](wild_a.json) | 21 | 452 | 514,014 | 62.5% | 63.2% | 56.0% | 62.1% |
| [Wild rook B](wild_b.json) | 9 | 92 | 105,130 | 68.8% | 69.6% | 56.0% | 65.6% |

**American crows.** Use [0444's](../0444-marked-american-crows/)
file excerpts. The lengths belong to entire files here. Whole
bird-day reassignments within sex and territory reached or
exceeded the juvenile score 492/1,536 times. For adults it was
5/16. These descriptive checks enumerate only active blocks.
A first test run stopped on a missing distance in a reassignment.
Computing distances also for new arrivals allows their clips to
take the place of a returning bird under a shuffle. No fit or
scoring criterion changed.

The four juvenile scores were 53.4%, 53.8%, 35.8%, 100%.
Quieter excerpts scored 52.3% overall. Keeping only files
with nonoverlapping quiet and loud excerpts gave 41.8%
and 62.0%, using 395 triples. The primary rule on the same
territory alone reached 60.9%, same sex alone 57.9%, any
rival 60.1%. Those tests have different focal birds.

**Jackdaws.** [0430's](../0430-contact-across-recordings/)
six birds with harmonic calls in T5 and T6. Only the actual
assignment among 720 matched the observed score. Recording
groups may not represent distinct days. Duration alone won
more comparisons. [0446](../0446-same-length-voices/) checks
an excerpt of fixed length.

**Wild rooks.** [0442's](../0442-hearing-a-nest-again/)
calendar dates. Requiring the same tree left 18 nests in
A, with 54.8% correct, and three in B with 73.2% correct.
The level control gave 60.0% and 72.4% respectively under
that restriction. The targets are nest labels and the signal
could include the nest's position. A was scored after B using
the same frozen comparator.

Run `python rook_distance.py` followed by `python run.py` in
the representation environment. Requires 0343, 0430, 0442 and
0444 feature files. To run individual evaluations, for example,
use `python run.py --tests juvenile adult jackdaw wild_B`.

**What changed.** A single example removes the large differences
in enrollment counts seen in 0444. It does not solve recognition
within a territory. Keep simple sound and duration baselines.
