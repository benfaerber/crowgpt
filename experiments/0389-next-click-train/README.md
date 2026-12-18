# 0389 · How much does the companion's delay tell us?

**2.4 milliseconds less error** on a forecast with about 600 ms of
absolute error. The whales often start near one another's beats in
[0388](../0388-between-the-beats/). A late start by the companion
predicts a slightly later next start for the focal whale, but the
improvement is small and uncertain.

[Plan](PLAN.md) · [Results](results.json)

## Predict a continuing sequence

At 1.5 seconds after a focal whale starts a coda, find the nearest
other whale starting within 1.5 seconds on either side, requiring a
valid preceding interval for each whale. Predict the time between the
focal start and its next start. Compare a ridge regression using prior
timing and already finished focal sounds with the same model adding
just the signed difference of these two starts. Fit on other dates.
The outcome already conditions on another focal start in 2–8 seconds.
This does not predict whether calling will continue. Bout selection,
identity and data quality checks are retrospective.

Of 3,933 codas, 2,264 have the required 2–8 s interval on both sides.
1,135 also have an eligible companion. Set aside 22 of those on the
additional date. For the 1,113 remaining comparisons in 118 bouts on
13 dates, a one-second delay adds 78–151 ms to the model forecast
depending on the training dates. The effect on *accuracy* is much
smaller.

| Question | Examples | Baseline MAE | With delay | Improvement |
|---|---:|---:|---:|---:|
| Primary | 1,113 | 601.5 ms | 599.1 ms | +2.4 ms |
| Fixed rhythm and quarter-delay adjustment | 1,113 | 603.5 | 611.6 | −8.1 |
| Two voices only | 574 | 649.3 | 645.6 | +3.7 |
| Companion starts later | 563 | 573.2 | 582.6 | −9.4 |
| Omit earlier companion times | 1,113 | 602.9 | 603.1 | −0.2 |
| Timing features only | 1,113 | 605.5 | 604.2 | +1.3 |
| Timing in reverse | 1,108 | 590.8 | 590.0 | +0.8 |

Mean absolute error (MAE) gives equal weight to bouts within dates
and to dates. The primary change is positive on 10 of 13 dates but
the paired 95% interval covers −3.8 to +7.5 ms. Date sign p = .231.
Date resampling keeps the out-of-date predictions fixed and ignores
overlap of training sets. Pooling examples changes the mean by +4.0
ms and lowers median absolute error from 391 to 381 ms. The extra
day gives +5.5 ms on four bouts. Neither clears the intended 25 ms
effect size. Negative differences are increases in error.

Both the phase delay and target interval subtract the same start.
Measurement error and reversion toward an underlying pace can generate
a positive coefficient. Comparable performance in reverse time
further limits a directional interpretation.

Run `run.py` with the two local tables for 0388. No predicted time
uses the companion's later starts. The reverse diagnostic builds a
new sample from reversed onset times and excludes all coda attributes.

**What changed.** A fixed rule asking one whale to correct a quarter
of the delay would worsen prediction. Check whether both next periods
vary together even when the current delay tells us little.
