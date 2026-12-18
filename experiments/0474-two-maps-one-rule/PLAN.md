# 0474 · Do the two maps use the same rule?

**Sensitivity audit.** In the study's code, the behavioral
distance matrix gets assigned a shifted version with a slightly
different variable name. Subsequent calculations use the unshifted
one. The acoustic code uses a shifted matrix, increasing all
off-diagonal dissimilarities by the same amount. This is in
addition to the fold alignment issue in
[0473](../0473-the-first-held-out-bird).

We have read the article and code, reproduced the behavioral
counts in [0469](../0469-decisions-on-the-last-day), and checked
the acoustic labels. No new map scores have been calculated.
Reconstruct the saved report before changing any processing.

* Compute the study's symmetric log odds distances and two-dimensional
  metric scaling, keeping original orders and initialization. Use
  older stopping behavior as necessary for replication. The saved
  point estimates are Q = 32.196 for choices and 11.587 for sound.
  Q is the ratio of average squared distances to centroids outside
  versus inside a functional class, giving classes equal weight,
  including the two singletons.
* Reproduce the 1,000 paired bootstrap draws (12 listeners, 45
  vocalizers, resampled separately) as closely as possible. Saved
  mean Q values 26.37 and 10.89. Check the random-grouping
  comparison as a separate question. Verify the source order
  and report any numerical differences.
* Vary the label alignment and the additive shift separately.
  Compare the published transformation, no shift on either map,
  the same shift rule on each (subtract each matrix's own minimum
  diagonal), and applying the acoustic offset to both. Also check
  applying the behavioral offset to both and the opposite asymmetry.
  Report any negative dissimilarities. Report paired differences,
  quantiles and the fraction of draws in which the behavioral map
  has larger Q. Use the same samples for all choices.
* Check sensitivity to dimensionality and initialization using
  converged solutions, matched class order, and direct comparisons
  of within- and between-family distances **before** projecting
  to two dimensions. A large change in the ratio would indicate
  sensitivity. Do not interpret it as an absence of categorization
  or as proving how the birds perceive meaning.
