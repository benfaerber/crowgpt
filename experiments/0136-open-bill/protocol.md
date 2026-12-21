# 0136 · Can silent frames recover more open bills?

Plan saved after inventory, before fitting. Internal validation on 0135
marks. The 66 visual intervals are a single AI reading. A negative frame
means no marked visible opening, which can include occlusion or the bill
leaving the strip. No independent human frame labels are available.

* Use 58 readable 51-frame recordings. Exclude 17 unreadable strips from
  training and visual tests. Each clip has a distinct uploader. Refit
  the 0133 locator after removing all groups shared with the 75 strips
  (five training recordings). Use no manual positions from 0135, audio,
  clip identifiers, target position or frame number as classifier inputs.
* Train a regularized tree ensemble on per-frame shape, gap contrast and
  temporal evidence in the silent video. Use the same one-frame bridging
  and two-frame minimum as 0135. Fit and choose the decision cutoff
  without access to test recordings. Use five shuffled folds of whole
  recordings (seed 136). For each outer split use four inner grouped
  folds to choose the cutoff giving best recall at ≥80% pooled precision,
  requiring at least 50 positive predictions. If infeasible, maximize
  precision subject to that count. Use 0.01 steps from .01 to .99.
* Primary measure is pooled frame recall on held-out recordings at the
  training-selected cutoffs. To claim improvement, require ≥80% observed
  precision and a positive lower bound for the paired recall gain vs the
  same-locator baseline in a 95% percentile bootstrap resampling whole
  clips (10,000 draws). Also report the original 0135 detector. This
  bootstrap conditions on the fitted predictions. It is not external
  validation. Compare event precision and recall using one-to-one matches
  within 120 ms at both ends. Report false alarms in all-negative strips.
* Separately train and calibrate only on the 47 older recordings and
  evaluate the 11 other readable recordings. Both sets appeared in 0135.
  Measure audio-boundary matches only after fitting, including all 75
  clips. Use held-out predictions for readable clips and an all-readable
  fit for the 17 others. No audio-based tuning. Export an all-readable
  fit for offline research. No deployment.
