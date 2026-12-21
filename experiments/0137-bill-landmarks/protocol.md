# 0137 · Direct eye and bill landmark detection

Plan recorded after point annotation and before training. This is an
internal test of silent single-bird video on the existing 0135 sample.
One AI reading of a high-resolution still supplies approximate points.
The earlier AI strip labels are an additional, imperfect reference.

* From each of the 58 readable recordings take the midpoint of the longest
  unmarked interval and, if present, the longest marked opening. Keep
  101 stills in shuffled order. Mark visible eye, upper tip, lower tip
  and, where discernible, the mouth corner. Mark an apparently closed
  bill with one shared tip. Ignore missing coordinates in the loss and
  localization metrics. Report support and disagreements with the strip
  labels. Do not edit those judgments based on detector performance.
* Train a compact convolutional heatmap model directly on 224 px square
  bird crops with random translation, zoom, reflection, rotation and
  brightness variation. No audio, call timing, manual crops or strip
  labels as predictors. Withhold whole recordings in five shuffled folds
  (seed 137). Use the same outer folds as 0136 if available for a direct
  comparison with its frame predictions. Do not tune on validation folds.
* Measure median distance and fraction within 10 pixels on the 224 px
  crop per landmark. Require both tips within 10 px on at least 70%
  of labelled stills and eye within 10 px on at least 70% of marked eyes
  before relying on the geometry. Compare with a training-fold mean point.
  Assess tip separation error, joint open-tip placement, and projected
  angle error at the mouth corner on labelled openings. This image-plane
  angle is a proxy. Eye-to-tip angles are not anatomical joint angles.
* Use predicted separation as a silent score. Report ROC AUC on stills
  against high-resolution annotations. Also score the 58 full clips
  against the original 0135 intervals. For the latter, use 5 px separation
  as a fixed diagnostic cutoff with 0135 one-frame bridging and two-frame
  minimum. Compare with 0136 on the same frames. Report errors on the
  previously missed clips. No claims about feeding, acoustic origin or
  real-world caller identity without additional labels.
