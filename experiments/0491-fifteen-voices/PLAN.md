# 0491 · Sort all fifteen calls into groups

Given the correct count of birds and exact balance, can
we recover **which** calls came from the same bird? In
[0458](../0458-three-or-five/) picking each call's two
or four nearest neighbors recovered all 15 lists at once
in at most 0.11% of sets. Requiring the groups to make
sense together might reduce errors. This is an artificial
sorting task. We use the 0490 draws seen in the preceding
count experiment.

* Among all divisions into three quintets or five trios
  of calls, minimize the sum of within-group distances.
  Use the whole-call comparison without fitted weights.
  Count an arbitrary tied optimum using the randomized
  input order as tiebreaker. Verify the exact algorithm
  against brute force on smaller cases and a 15-call case.
* Report the adjusted Rand index, the proportion of true
  same-speaker pairs found, the fraction of calls with
  their whole group correct and the fraction of sets with
  all groups recovered. As in 0490 average recording groups
  or dates equally within sites, then sites equally.
  Look for mean adjusted Rand index of .30 or more and
  at least 1% exact solutions in both species and at both
  counts, beating both duration and level.
* Compare with first 75 ms, duration, level, shuffled
  identities and rook sets within one recording. Reuse
  the exact independent samples, scrambled samples and
  recording samples of 0490. Also show a deliberately
  informed upper comparison for the balanced design, the
  fraction of examples on which **some** optimal solution
  is exactly right, for ties.
* Can the gap in the objective between first and second
  place flag reliable solutions? Show the top tenth of
  each date, species and count separately. Normalize the
  gap by the root mean squared residual of the distances
  after removing additive call-specific offsets. Random
  grouping is uniform over unordered partitions, with
  no adjustable probabilities. These thousands of samples
  recombine calls from very few actual groups.
