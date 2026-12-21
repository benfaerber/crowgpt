# 0185 · Can we separate birds of the same sex?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Use the most common site and device outside the original pair.
Train on 89 original clips and test on 68 additional clips, omitting
each query date from training. Require two remaining training dates
per name. Give both names equal weight in each of 12 binary comparisons
and then weight comparisons equally. Spectrum scored 73.5%, the older
feature 73.1%, quiet audio 66.9% and count 58.4%.

Across the combined set, a three-date nearest-reference test matched
on count yielded 60.7% for spectrum on 128 queries of eight birds.
Matching the two reference distances in calendar time within 31 days
left 98 queries and 57.7% (bird resampling range 46.8–72.0%).

A separate leave-date-out centroid analysis used 130 bird-days,
including two singleton names that cannot supply their own reference.
Scales use all unlabeled observations. Shuffling bird-day labels
within sex 999 times put spectrum above all shuffles. The quiet and
count controls also beat shuffled labels. This permutation breaks
seasonal and contextual associations as well as identity.

**What changed.** Keep a background control in every identity test. The time-matched evidence remains inconclusive.
