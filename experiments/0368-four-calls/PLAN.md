# 0368 · Four alternating calls

Two of the [0359](../0359-social-notebook/README.md) examples contain
four alternating calls. An evenly spaced series from each of two birds
can produce this impression without either listening. Can their own
rhythms and the need to fit the calls side by side explain it?

The two examples were selected deliberately. These data have already
informed the short-lag analysis. This is a new, exploratory check on
the same recordings. Fix the rules here before counting four-call runs.

## Primary test

Use the marked non-song 2020 and 2022 calls from 0340. Consider
non-overlapping five-second blocks per file, starting at zero through
the last complete block covered by the marks. Require that **every**
mark intersecting the block be a positive-duration, individually
named, non-song call fully in the block, that the calls do not overlap
and that exactly two birds call, each at least twice. Intervals are
half-open. A boundary shared by two calls is acceptable.

Keep each bird's call durations, order and all intervals between its
starts. Uniformly translate its **entire** series within the block,
independently for each bird. No call wraps at the end. Condition on
all calls fitting without overlap, as in the selection. Use integer
microseconds including endpoints, so the observations must always be
feasible. The number of legal placements for any relative offset is
the number of translations that fit both series. Sum their weights
analytically between changes in relative order and feasibility.

Each block gets one vote. The outcome is whether at least one string
of four consecutive calls alternates (ABAB or BABA). Use the exact
upper tail for the sum of independent Bernoulli variables with the
corresponding conditional probabilities. Also report the lower tail,
the predicted and observed fractions, number of informative blocks
(0 < p < 1), directions by colony, and a 95% interval for the
difference by resampling whole dates within each colony 20,000 times.

Call an excess convincing here only with p ≤ .01, a positive lower
date bound, excess in each colony and at least 20 informative blocks
on at least 6 dates. A common transient stimulus, the positions of
bouts relative to block boundaries, serial dependence, observer
selection and local changes of tempo could all violate the clock null.
Even a pass would not show that either bird answered.

## Checks

- Compare to shuffling order uniformly with the same numbers of calls
  per bird, ignoring rhythms. Also translate each train without checking
  for cross-bird overlaps. Assign simultaneous starts alphabetically
  only for this last comparison. Neither simpler reference decides the test.
- Repeat the exact calculation with a 50 ms minimum gap between any
  calls, moving five-second boundaries by half a block, and using four
  or eight seconds instead. Exclude the two recordings featured in the
  four-call examples. Split the primary result by mate status and by
  colony. Inspect the remaining 2021 recordings separately, including
  the changing bird with no mate assignments for this year.
- In the independently miked flock of 0342, apply the five-second
  procedure to the recorded **starts** alone. Its durations are
  placeholders. Use distinct microsecond starts (one microsecond
  duration) and report day one separately. The flock and species
  differ. This is a comparative tool check.
- Verify the analytic answer on all small placements, including ties
  at boundaries, and contrast artificial alternation with independent
  placement. Report any evidence of **less** alternation explicitly.

This conditions on the presence of both birds in a brief interval.
An excess of mates active in the same five seconds could remain even
with no special order inside those seconds.
