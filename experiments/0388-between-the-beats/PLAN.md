# 0388 · Where does a second whale come in?

An exchange with regular four-second repetition can produce overlapping
calls again and again by accident. Does the **relative phase** of two
whales' click groups (codas) favor shared starts across exchanges?
Overlap, matching and a rhythm of roughly 3–5 seconds are known.
The question here concerns the interiors of established sequences.
The same timing comparison could apply to other social animals.

Before scoring I checked inventories, including lengths, shared
recordings, clock precision and corrupt intervals. Two tables share
at least 3,736 tag, caller and timing signatures. Use the one with
explicit bout and day information. Set aside its one extra day,
absent from the other inventory, as a small separate check. Use only
local caller indices within a tag and bout. Keep codas of at least
three clicks with positive intervals adding up to their duration
within .1 ms. Drop both voices at exact tied starts from the points
used to estimate phase (seven ties). Treat malformed, tied and
short codas as breaks, not a license to join distant observations.
Use names and social-unit codes only for sensitivity, never to
connect two whale indices across recordings.

## Primary measure

In a run from A take each interval between consecutive starts
2–8 s apart. Require an earlier and later interval of 2–8 s from A
as well. Find B starts strictly inside that interval, also requiring
a B start 2–8 s before and after on its own train. Count each direction,
including all different voices in a chorus. Phase is the fraction
of the interval elapsed when B starts. At phase zero or one both start
together, at a half they alternate. Average cos(2π phase) over these
opportunities within bout, then within date weighting bouts equally,
then across dates equally. A score of zero corresponds to no preferred
phase on this axis, +1 to perfect alignment and −1 to alternation.

Test for a positive mean with an exact one-sided sign flip on collection
dates. The null assumes symmetry under half-cycle rotations with dates
independent. All contributions from each date move together. Report
95% date resampling intervals, every omitted-date estimate and pooled
phase counts including the fraction within a quarter cycle of a start.
Repeat weighting all opportunities equally. Require at least six dates,
mean ≥.15, p ≤.05, lower bootstrap limit positive, every omitted-date
mean positive and a positive estimate after removing the largest
social unit by row count. Check the additional day without refitting,
requiring at least three contributing bouts for a replication claim.

## Checks

* Rotate a whole bout by a random phase 99,999 times. For reciprocal
  observations use opposite shifts so one duet does not count as two
  independent phases. Use the same phase shift for all pairs in a
  chorus. This is a reference for alignment, not a generative model.
* Repeat within two-speaker bouts only, with only 3–5 s intervals
  on both trains, and with no neighboring-interval requirement.
  Repeat omitting phase observations within 50 ms of either start.
  Compare relative duration of the clock interval and proximity
  to an edge to show selection effects.
* Simulate independent renewal trains **beginning together** and cropped
  to the same observation length. Compare to independent trains with
  random initial offsets. Same approximate tempo and observed number
  of voices per bout. A shared beginning with no subsequent interaction
  could itself drive alignment. Retain the same aggregation and filters.
* Use the other release as a data check, not independent observations.
  Report leading-five-character day coverage and compare starts,
  durations and caller indices without assuming identical bout keys.

No claim of hearing, active adjustment or symbolic content from phase
alignment. Shared pace, endpoint selection, source assignment and
propagation delays can all affect it. A separate prospective prediction
test will ask if a new phase error forecasts the next onset.
