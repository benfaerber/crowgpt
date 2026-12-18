# 0538 · A second voice in the main recordings

0525 compared calls from two tables, often with a
large majority of shared time. Do we still hear the
second bird on the other side of the very same
collisions? Use the room microphones alone, with
no candidate or sensor information at decision time.
Lock this before computing residuals on main positives.
Check the 3,072 examples first. Reserve the other
22,734 for a larger test of the same rule.

* Use positive main events with another bird marked
  for ≥20 ms. A control needs >10 ms clear. Follow
  the format, padding, duration floor and matching
  rule of 0525, separately in each sample. No more
  than one positive per episode in the primary test.
  Report losses. Use the primary residual ranking and
  cutoff. Show results by shared fraction, group, same
  file, same named caller and same date. Report the
  level, entropy, two-microphone and normalized results.
  Require 70% for every group with at least 30 pairs
  and at least two such groups, as in 0525.
* Match again on **both** length and first-mic RMS
  within 20% in the same recording, and require a
  clear control. Is there still a gain? Show what the
  screen would retain and reject on all eligible main
  events including ambiguous intervals. Test how the
  positive predictive value depends on the base rate.
* Use the second table only for time and identity up
  to this point. For the paired crops at the same
  collision in the 0525 sample, compare residuals for
  each, including the ratio of focal lengths. Show
  whether a stronger residual is often associated with
  which cut was placed in the overlap table. Linked
  marks can share an episode. Count files and report
  these as paired descriptive measurements.
