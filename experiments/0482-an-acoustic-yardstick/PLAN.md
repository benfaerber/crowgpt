# 0482 · Is grouping by function hard to get from sound alone?

The [corrected](../0473-the-first-held-out-bird) 11-way linear
classifier has a 75.2% family rank score. Using the original
distance comparison the [listeners](../0481-subtracting-the-calendar)
score 89.5%, or 85.4% after history adjustment. A classifier's
errors can depend strongly on what else it must distinguish.
Try a direct two-type comparison with the same spectrogram inputs,
without using functional labels, choices or calendars to fit models.
We know the reference scores and class totals. No scores on these
other comparisons yet.

**Primary model.** For each of 55 pairs classify each type against
the other, on the same first 40 principal component scores. Fit
linear discrimination with equal priors and a shared within-class
covariance for each training fold. Hold out all calls of one
vocalizer at a time. Distance is balanced accuracy, weighting the two
types equally, and all examples equally within type. No behavioral
fitting or projection. Report all six within-family distances,
how often a related pair is closer than an unrelated one (ties
half), and rank among all 1,260 possible family assignments with
song and begging held fixed. Compare the symmetric distance matrices
by Spearman correlation. Repeat with equal weight per held-out
vocalizer within type.

**Descriptive sensitivity.** Compare fixed alternative measures
using the same 40 scores. Nearest example from a different caller
within each binary problem, a kernel classifier using the mean
Gaussian similarity to the two pools of examples from other callers
(fixed bandwidth equal to the median Euclidean distance in a
deterministic sample of all calls, plus half and twice), and
Euclidean separation of the two centroids in the whole set. Also
check the second published classifier and both classifiers in the
provided acoustic feature space. Keep all the results. The strongest
of several scores is no unbiased estimate of generalization. This
cannot show how the birds perform the task.
