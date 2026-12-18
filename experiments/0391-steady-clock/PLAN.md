# 0391 · Can a steady beat explain the shared change?

0390 found a 102 ms advantage for periods paired in order relative
to crossed periods. Agreement on the direction alone was only 54%
and the rotation p was .0276. This is follow-up on seen data.
Do not treat the extra date as a new validation set again.

## Keep each train on its own beat

A cyclic change of the periods preserves the end points of each run.
It can change the average phase of the internal starts. A steady beat
with small independent timing deviations might then appear coordinated.
Use the same bouts and score, with 19,999 new draws.

* **Primary.** Draw a straight grid between a train's first and last
  start. Keep each interior deviation from that grid. Rotate just
  the series of deviations at the interior positions. Hold the
  endpoints fixed and discard rotations creating periods outside
  2–8 s. Draw uniformly including the original. The mean time,
  fitted endpoint pace and empirical jitter around the grid are
  fixed. This can change individual periods. Keep three-start
  trains intact and report a version where both trains can move.
* Alternatively keep exactly the observed intervals and rotate
  them as in 0390, then translate the whole series back to the same
  mean time of *interior* starts. These times determine the eligible
  anchors. This may move a train's first and last starts or overlap
  a neighboring train. Use only the original run pairings within
  their bouts and report the effect with and without translations
  above half a period. Use this as a diagnostic.
* Preserve the bouts and opportunities in the observed data and
  bound the influence of individual changes. Cap the signed gain
  at ±.25 s. Check the median over bouts, leave-one-bout-out
  mean and pooled result. Show what fraction of total unweighted
  gain comes from the top ten opportunities. Require at least
  ten comparisons on a date for a second view of date variability.
  Weight social units equally and report unit omissions. Repeated
  days in the same unit may not be independent.
* Independently parse the raw table and match all four periods by
  direct enumeration without importing 0390. Recheck the extra
  day, every date count, gain and direction. Recalculate on the
  subset of calls with matching tag, speaker, onset and duration in
  the earlier table. Gaps left by unmatched rows break sequences.

Require p ≤.05 with fixed endpoints and jitter, a positive observed
gain among movable pairs, positive mean with capped influence,
all unit omissions positive and an exact audit match to describe
the result as robust against this explanation. The capped estimate
and the extra-day sample size matter even then. This framework
does not distinguish response to one another from a common clock
whose pace changes over time.
