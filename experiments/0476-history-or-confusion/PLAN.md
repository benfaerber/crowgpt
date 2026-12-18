# 0476 · What predicts which foils cause errors?

[0471](../0471-yesterdays-rule) found a strong carryover from
yesterday. [0474](../0474-two-maps-one-rule) found functional
clustering of final-day errors. Can the same held-out decisions
be predicted by learning history, category similarity or both?
This is a follow-up with known aggregate and early results.

**Primary sample.** The 59,084 unrewarded trials from the final
day of each test. In each listener-day, compare every pair of
different foil types for which one trial was interrupted and the
other was waited out. Predict which was waited out. Assign half
credit to ties. Weight days equally within listener and listeners
equally overall. Also report conditional log loss in bits.
These pairs overlap. Compare models by held-out **listener**.

Train a paired logistic model on the other listeners, evaluating
each listener once. Counts can represent all discordant trials in
a foil pair. Give each training listener the same weight and the
equivalent of 100 pair observations per day on average. Penalize
the sum of squared coefficients with weight one. No feature tuning.
Use features available before the decisions. Today’s target and the
prior schedule are given. No response or individual baseline from
the held-out listener enters training.

* **Foil** category intercepts in all models.
* **Current task** all directed foil × target interactions, plus
  same functional family and corrected symmetric acoustic distance
  from the linear classifier. Scale distance by its off-diagonal
  standard deviation. No map projection.
* **History** time since this specific foil was last offered a
  reward (1, 2, 3, 4–5, 6–10 or more days, relative to never).
  Include earlier training labels, even dates omitted from the
  analytic sample. No labels from future dates.
* Fit current task and history separately and jointly. Primary
  question is whether history improves the full current-task
  predictions on held-out listeners. Compare bits and direction
  for each listener. Report how much is left after yesterday
  alone, and how much current-task information helps beyond
  history. Also compare sound only, family added to sound and
  history, relatives of recently rewarded types, and a check
  training and testing only on first logged names. Recheck by
  holding out whole boxes. Give interval estimates by resampling
  held-out listeners, conditional on the fitted predictions.
  No inference from treating trial pairs as independent.
