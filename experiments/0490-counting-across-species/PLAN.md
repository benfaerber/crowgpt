# 0490 · Counting across species

[0458](../0458-three-or-five/) had very unequal sensitivities
to three and five voices. Learn to read the full distribution
of nearest neighbor distances from the **other species**.
As before this uses artificial, perfectly balanced groups of
known identities or nests. Neither species is fresh after
0449 and 0458. The same birds and call files are used again
in new combinations.

* Use 1,000 independent draws per count, recording group and
  date as in 0458. Keep sites A and B separate, with equal
  weight by site then date. For each call subtract the
  distance to the closest other call and divide by the range
  over its 14 neighbors. For ranks 2–13 take the means and
  standard deviations across the 15 calls, giving 24 features.
* Scale the features on the training species with equal
  weight to dates within each site and to sites. Logistic
  regression with C = .01 on weights summing to 2,000
  examples. Threshold at probability .5, split ties. Predict
  rook nests from jackdaw contact groups and vice versa.
  Full untrained sound is primary. Also try first 75 ms,
  both weighted variants, duration, level, and compare with
  0458's zero-threshold rule on the same draws.
* Show balanced accuracy and both individual sensitivities,
  as well as within-group area under ROC. Same target as in
  0458, at least 65% balanced accuracy, neither sensitivity
  below 55%, better than duration and level in each species.
* Evaluate without refitting after scrambling identities
  within group and on uneven counts (3,5,7 vs 1,2,3,4,5).
  Test rook calls within one file. Also apply the first
  75 ms weighted jackdaw model before each rook call on
  dates with enough usable background, comparing to the
  same model on the signal.

No significance tests using resampled calls as independent
field trials. No claim that either species itself performs
this calculation.
