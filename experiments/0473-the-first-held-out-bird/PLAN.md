# 0473 · Are the category labels the same in every fold?

While preparing an acoustic comparison for
[0471](../0471-yesterdays-rule), we found **one** of 45 held-out
vocalizers with different row counts in two classifier tables. We
have checked counts, inspected the study's programs and identified
a specific explanation. In fold one the order of the first
occurrence of classes in the training array changes. This
permutation of the rows gives the right counts. The code appears
to use this local order on *both* axes for one classifier. We
have not refitted its discriminants or measured the downstream
effect yet.

* Read only the numbers, names and class labels. Check the
  contiguous vocalizer reconstruction against both classifiers'
  row totals in every fold. Verify the number of held-out cases
  for every call type and the label order implied by every
  training set.
* Independently fit equal-prior linear discrimination on the
  specified first 40 spectrogram scores per training set. Compare
  every cell of every held-out confusion matrix under the two
  orders. Inspect the significance cutoff for discriminant axes
  if the full set does not reproduce predictions.
* Report the changes to true-type totals, correct counts, mean
  class recall, total accuracy and acoustic confusions with
  members of the same functional family. Keep the release intact
  and the derivation reproducible. No inference about the
  scientific claim until the map calculation has been checked.

Another possible source of sensitivity is a constant added to all
off-diagonal acoustic distances in the study's mapping code. The
analogous behavioral assignment seems to use different capitalization
from the variable subsequently used. Test that separately.
