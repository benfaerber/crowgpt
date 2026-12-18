# 0436 · Is there information inside a call once duration and level are similar?

0435's cross-colony result weakened on matching. In particular
one of the females contributed just one matched comparison.
We have seen the full-clip scores and the label and length
distributions. This follow-up asks if different measurements
and a **matched training contrast** do better. It uses the same
examples and needs independent replication.

* Keep a 160 ms window centered on each original 0343 clip
  of sufficient length. No padding. Use the strongest channel
  as in 0343. Verify each input against its stored sample
  digest. Estimate pitch candidates through the short-frame
  autocorrelation between 150 and 1,600 Hz, periodicity,
  spectral centroid and spread, energy distribution, spectral
  flatness and changes across frames. Also extract the same
  two learned and spectral blocks as 0343 for the center alone.
  Do not feed the full duration or absolute level into this
  acoustic model.
* Compare one selected case with one control of the same female
  in the same file. Require lengths within 50 ms, level within
  3 dB and the same channel, as at the end of 0435. Train only
  on similarly matched calls of other females in the **opposite
  colony**. Use the combined set of selected cases and extra
  observer labels there to include enough examples. Fit a
  logistic contrast of within-pair differences with no intercept,
  C=10, standardized using training clips alone. Give each
  female equal total weight, pairs equal within female. Normalize
  total training weight to the number of distinct training clips.
* Primary. Use the combined central measurements (embedding,
  spectral summary and acoustic trajectories). Report all
  females, including thin cells. For the primary summary require
  at least five distinct cases and five distinct controls per
  test female in the matched comparisons. Give each qualifying
  female one vote. Seek ≥65%, above half in both colonies and
  p ≤.05 in a two-sided test of absolute distance from half
  under exhaustive individual label reversals on both sides.
  This conditional sign test treats the direction of the
  matched contrast as exchangeable within individuals.
* Controls. Report each input block, the full original sound,
  length and level alone and together, the same audio recipe
  on the nearby 160 ms gap, and one-to-one matches minimizing
  the absolute duration and level differences. Compare a
  25 ms and 1.5 dB limit. Check the observer labels absent from
  the selected set in the held colony. These are secondary and
  do not substitute for the primary result. Matching changes
  which calls remain. The study does not specify that the
  comparisons are ordinary non-nest calls.
