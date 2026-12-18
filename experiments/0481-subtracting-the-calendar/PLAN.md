# 0481 · What happens when we subtract the calendar?

There are two signals in the same table. In
[0474](../0474-two-maps-one-rule) the functional families grouped
more tightly by rank in the choices than in the linear classifier.
In [0477](../0477-the-erased-calendar) the asymmetry reconstructed
79 consecutive links. Can we reduce one signal without losing
the other? We have already seen the unadjusted outcomes and
[0476](../0476-history-or-confusion) showed that the logged reward
history improves matched predictions.

* Use 0476 to learn the six recency coefficients from the **other
  test boxes**. Include foil type and all directed goal × foil
  interactions. No explicit family or sound feature. Each estimated
  coefficient is relative to a type never previously eligible for
  food in the records. Remove just this estimated history term
  from the final-day wait log odds of each foil in the held box
  using an empirical half-count in both cells. Use a common offset
  per row to preserve its total number of waits. Leave today's
  target decisions intact.
* Apply the fixed decoder from 0477 to the adjusted error tables.
  Report raw and half-count baselines, the adjusted result, and
  an overcorrection check with the adjustment doubled. Also measure
  the score of the known path relative to a shuffled path. An
  overcorrection could invert the calendar. This is a diagnostic
  using the dates for adjustment, not date-free prediction.
* Recompute the unprojected symmetric log odds distances, comparing
  within versus across functional families by rank. Compare the
  actual grouping to all 1,260 partitions of the nine types in
  non-singleton families. Keep song and begging as singletons.
  Compare to the classifier in 0473 and to an expected table using
  **only** recency and the observed row totals. Check sensitivity
  by dropping one listener at a time after cross-fitting.
* As a model-free check within each day, take two different foils
  neither of which has ever been a target (including earlier
  training). One must be in today's family, the other outside it.
  Compare waits within listener, day and foil type, weighting
  each type equally within side and averaging days per listener
  then listeners. Give the per-listener effects and an exact
  positive sign-flip reference. This cannot control sound
  similarity. The design need not cover every family equally.
