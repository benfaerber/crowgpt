# 0527 · Keeping one call

The time audit found no raw overlaps among retained
events themselves. Of 2,576 cross-table references with
≥20 ms from a different bird, the retained call is longer
in 2,525 cases. Test whether a simple selection rule
explains both observations. This is retrospective.

* Pool the 37,409 focal rows from both tables. Within
  each recording sort by decreasing duration, rounded
  to the nearest ms, breaking ties by onset then ID.
  Retain a row if it does not conflict with any
  previously retained row. Conflict means intersecting
  after 10 ms of padding at both ends of each, irrespective
  of bird. Touching edges do not count. Use integer ms.
  Compare predicted and observed membership, emphasizing
  sensitivity and precision of rejection. Target ≥90%
  on both rates in the two largest cohorts.
* Compare to earlier onset first, shorter first, distinct
  birds only, no padding, 5 or 20 ms, touching edges,
  and using float times without rounding. List unresolved
  cases by role and cohort. Probe whether the role can
  bias any biological inference about call length,
  speaker change or age in these animals. Nothing here
  would identify the exact selection code.
