# 0528 · Is one call kept per cluster?

The duration-first greedy rule in 0527 predicted
3,346 exclusions with eleven false positives, missing
438. If a short rejected event connects two others,
greedy selection can keep both outside events.
Test whether taking only the longest in each
**connected component** resolves the difference.

* At integer milliseconds connect intervals with gap
  strictly below 20 ms, including the same bird.
  Take connected components by file and keep one
  longest interval, resolving ties by start then ID.
  First pool both focal tables only. Then add partner
  entries missing from the focal tables and report on
  the original focal labels. Compare sensitivity and
  precision to 0527, and count how often the main table
  actually kept zero, one, or more than one per component.
* Audit direct conflicts with a longer mark whether
  rejected or retained. Compare to rejecting any
  interval with a longer direct competitor. Show the
  effects of processing order and tie handling. The
  exact selection code is unknown. No claim about
  intent, timing preferences or universal filtering.
