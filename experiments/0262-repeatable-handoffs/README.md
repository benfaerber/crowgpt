# 0262 · Predicting the order of unusually close switches

**Using other dates got 23 of 26 quick switches right. Using only
earlier dates got 17 of 25.** This is a retrospective diagnostic
of 0259. We know the identities of both birds and select switches
by their delay before asking about order. It is a poor predictor
of who will call next in a recording.

[Design](PLAN.md) · [Results](results.json) ·
[Original test](../0259-validate-turns/README.md) ·
[Date fields](../0263-recording-conditions/README.md)

## Where it works

Choose the direction with the higher average rapid-switch score
in 0259 for that pair on the training dates. For each target,
withhold its entire date. Use the original set of 385 switches,
which by design has both directions in a file and repeated
recordings of the pair on three or more dates.

| Gap | Right | Total |
|---|---:|---:|
| 0 to 300 ms | 9 | 9 |
| Over 300 ms through 1 s | 14 | 17 |
| Over 1 through 3 s | 9 | 21 |
| Over 3 through 10 s | 46 | 92 |
| Over 10 through 60 s | 110 | 246 |

Six pairs on 14 dates contributed the 26 fast switches. The
predicted direction was fast in 23/188 switches (12.2%) and
the reverse in 3/197 (1.5%). Across all delays the order was
right in just 188/385. Performance when the delay is already
known is different from the chance of observing a quick change.

For the 26 close ones the direction toward the bird producing
more sequences on other dates got 18 right. Using activity
inside the target file gave 14 right and three ties. Comparing
each bird's rapid transitions with other partners only, where
both had estimates, gave 5/22. That can reflect a few groups
and a cyclic pattern of preferred directions. It does not by
itself demonstrate a partner-specific signal.

## Checks and limitations

| Set | Other dates | Earlier only |
|---|---:|---:|
| All eligible | 23/26 | 17/25 |
| Matching day in file name and table | 21/24 | 15/23 |
| Whole months withheld | 23/26 | 17/24 |
| Completely clean recordings | 12/14 | 8/14 |
| Delays over 100 ms | 18/22 | 14/21 |
| Both sequences have multiple calls | 7/10 | 6/10 |

The earlier-only activity baseline got 16/25. All forecasts
reuse a cohort defined retrospectively. Even the chronological
scores are conditional on later eligibility. Neither the test
definition nor the data are new here. Removing possible date
mismatches gave p = .0098 on the original daily statistic.
Dropping any one date retained a positive mean. Conditionally
shuffling the gap scores among switches of a pair within a
recording met or exceeded the observed statistic in 2,058 of
100,000 draws. This requires exchangeability of gaps within a
file and pair. It can break genuine time trends and production
constraints as well as any reply timing.

Run `run.py` after 0256, 0258 and 0259 with the metadata reader
from 0263. A three-day synthetic example checks the two
randomizations against all eight assignments. A second case
checks that recording weights survive unequal counts.

**What changed.** Keep the rapid asymmetry as a hypothesis about
interactions. Preserve caller, gap, date and annotation status
in future exchange analyses. A live forecast needs a much larger
sample and a separate test of who else was available to call.
