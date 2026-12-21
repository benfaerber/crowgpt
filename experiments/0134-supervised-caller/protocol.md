# 0134 · Can a model learn a reviewer's caller choices?

Plan recorded after counting labels and screening repeats, before fitting
or scoring 0134. The earlier studies informed the features and used these
same recordings. This is internal validation of one person's visual
judgments. There is no independently localized sound source.

## Units and targets

Use the two first human exports (73 + 46). Require distinct uploader and
clip IDs. Apply the 0133 near-copy rule across both decks, regardless of
which side a bird appears on. Keep the first card per component in original
deck order, independently of its label. That leaves 116 cards. Use the 70
A/B labels as signed preferences. A second, exploratory task uses every
retained card to predict whether the reviewer picked exactly one bird.
Neither, Both and Unclear all count as no single choice in that task.

## Design

* Assign five folds without labels, shuffling each deck with seed 134.
  Split by recording after deduplication. Score each card only while
  withheld. Refit all learned preprocessing including head location
  without the test fold. For training features also withhold each
  training card from its own head locator. No caller labels enter head
  location. Use the existing development head points only. Do not use the
  full-data 0133 detector, old caller scores or AI votes as features.
* Train a linear ridge preference model on A minus B, no intercept.
  Swapping the birds must negate the score. Standardize by training RMS,
  cap scaled features at ±3, ridge penalty equal to training sample count.
  Freeze settings without accuracy-based tuning. Compare motion around
  the estimated head to the rest of the crop, changes at call boundaries
  and a temporary change in pose. Add alignment with the measured audio
  envelope and its changes. Audio alone is shared between birds.
* Primary metric is accuracy of the combined model on the 70 withheld
  choices, counting ties as misses. Test above chance using 9,999 random
  A/B flips, rerunning the supervised fit in each fold on every draw.
  Require one-sided p < .05 and accuracy strictly better than choosing
  the larger midpoint box, using just video with call times, and applying
  the trained combined model at ±320 ms offsets (mean margin). Also
  compare with the same video features and a displaced audio envelope.
  No claim of an audio benefit from beating chance alone.
* Report results by deck and a separate 0132-to-0133 transfer check. The
  latter tests the harder tracking conditions without training on 0133.
  The secondary single-choice task uses a symmetric pair representation
  and regularized logistic regression. Report held-out ROC AUC and
  compare accuracy with always expecting one choice. Do not gate or filter
  the primary test on this model. Export final fits for local research.
