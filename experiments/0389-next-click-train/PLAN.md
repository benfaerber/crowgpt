# 0389 · Does a late companion forecast a later next start?

Before scoring the phases in 0388, specify an incremental prediction
test. If two whales regularly come in together, a companion's delay
might forecast when a continuing whale starts next. Compare to a clock
fit using the focal whale's own rhythm and the companion's earlier
history. This tests timing information available in an exchange, even
if the underlying relation is due to a common beat.

## Sample at a landmark

Use the tables, dates and filtering in 0388. One row per focal start
A, with a preceding and following focal start each 2–8 s away.
Condition on a continuing rhythm. At **1.5 s** after A starts, take
the nearest start B by any other whale within ±1.5 s of A. Require
a valid preceding interval on B of 2–8 s and use the closest eligible
B, breaking ties by earlier time. Never require B to continue. Compute
A's next start interval as the outcome. No future codas are features.
Call attributes are restricted to events complete before the landmark.

## Prediction

For each omitted collection date fit ordinary ridge regression on the
others. Standardize continuous inputs using the training rows only,
fit an unpenalized intercept, penalize by 5 times the squared norm.
Use one fit on all initial dates when testing the extra day.

* Baseline. Two previous intervals of A (second if available), flags
  for missing history, click counts and durations of A's preceding
  and current coda, flag for incomplete current coda. Include B's
  previous onset relative to A, and B's previous inter-onset
  interval when available, measured **before** the selected B.
  Include the number of previously heard voices up to 1.5 s before A.
  Missing intervals take 4 s, unavailable click counts and durations
  zero. Fit individual rows equally. Clip predictions to 2–8 s.
* Add just the signed B minus A delay in seconds. Prediction at the
  landmark can know if the other whale is early or late. Measure the
  reduction in absolute next-onset error, equal bout and date weight.
  Predict positive coefficients, positive gain on six or more dates,
  mean gain ≥.025 s, one-sided date sign p ≤ .05, and 95% date
  resampling interval above zero. Report median absolute errors,
  pooled errors, coefficients and individual date differences. In
  the extra-day check require at least three bouts and positive gain.

## Diagnostics

Compare with a fixed rhythm rule: average 4 s and the last A interval,
then add one quarter of B's delay. Repeat the fitted test for two-voice
bouts, for B arriving after A, and with the last B times removed.
Run in reverse time, predicting a previous onset given later starts
using timing features only in both directions. Dropping the start
requirements at bout edges or allowing arbitrary future lengths
would change the estimand. Report sample losses.

The A onset appears with a minus sign in both the delay and the
forecast interval. Regression toward a common beat, selection on B
timing or simple shared pacing can make this test pass. It could
demonstrate information for prediction without adjustment, causation
or intention. Check these alternatives before interpreting the result.
