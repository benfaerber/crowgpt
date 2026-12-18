# 0481 · Subtracting the calendar

**Most of the calendar fades. Most of the family grouping
remains.** Removing the estimated effect of recent training
reduced correctly reconstructed transitions from **79 to 20
of 119**. The chance that a related pair ranks closer than
an unrelated pair moved from **89.5% to 85.4%**. On types that
had never earned food, every listener waited more often for
relatives of today's target than for other foils.

[Plan](PLAN.md) · [numbers](results.json) · [analysis](dehistory.py).
Run `python run.py` with the environment for
[0476](../0476-history-or-confusion). No external models.

## First, a test without a model

Hold listener and final day fixed. Consider only foil types that
had never been assigned a reward, even in earlier training in the
archive. Compare those in the same functional family as today's
target against the others. Give each type on a side equal weight,
then days per listener, then listeners. This is about **today's**
family, unlike the delayed transfer test in
[0472](../0472-what-carried-over).

| Foils | Days | Related trials | Others | Related wait rate | Other wait rate |
|---|---:|---:|---:|---:|---:|
| Never targets | 46 | 2,157 | 9,306 | 59.4% | 42.3% |
| Also omit song and begging | 44 | 2,023 | 7,414 | 60.4% | 43.6% |

Both contrasts were positive in **12/12 listeners**, one of
4,096 possible sign patterns as extreme under independent
symmetric effects. All nine non-singleton targets occur, but
only two to eight days per type in the first test. The same
call types and recordings recur across listeners. This is an
association with functional grouping that can include acoustic
similarity and stable differences in how difficult types are.

## Estimate and remove one part of training history

Train the paired choice model of 0476 on all listeners from
**other playback boxes**. Include foil type, the directed
target–foil pair and the six recency indicators. Supply no family
label. The estimate for a type rewarded yesterday was +1.90 to
+2.25 in natural log odds across the four training sets. At
6–10 days it fell to +.48 to +.60, relative to no recorded
assignment so far.

Use the known calendar to subtract just that term from each
foil's empirical log odds with half a count added on each side.
Restore each row's observed total number of waits by shifting all
its foil log odds together. Keep the target decisions intact.
Run the fixed order search of
[0477](../0477-the-erased-calendar) on each resulting table.
Also use the unprojected distances in
[0474](../0474-two-maps-one-rule) to compare the six related
pairs to the 49 unrelated pairs. Among all 1,260 partitions
of the nine multi-type calls, how many score at least as well
as the functional grouping?

| Error table | Links | Earlier/later right | True path score | Family rank score | Maps as good |
|---|---:|---:|---:|---:|---:|
| Observed | 79 | 523/650 | 3.06 | 89.46% | 5 |
| Half-count smoothing | 79 | 523 | 2.96 | 89.46% | 5 |
| History removed | 20 | 377 | 0.61 | 85.37% | 12 |
| Twice the adjustment | 4 | 305 | −1.99 | 77.89% | 65 |
| Simulated from recency and observed margins | 113 | 597 | 2.79 | 71.09% | 57 |
| Corrected linear sound model | — | — | — | 75.17% | 18 |

The expected path score under random ordering is zero by row
centering. The adjustment leaves a positive residual. Doubling
it reverses that residual. Simulated tables use known chronology
and are a diagnostic only. The functional rank after adjustment
stays between 83.7% and 88.1% dropping one listener at a time
after fitting. The prevalence of calendar cues and sensitivity
to history are both measurable.

## What changed

The ordering result prompted a check of an alternative explanation
for the functional grouping. Training history can contribute to
that grouping. It looks insufficient to explain it all. The
correction is a fitted sensitivity test using the actual dates.
The schedules are observational here. A difference from one linear
sound model is insufficient to rule out other acoustic explanations.
