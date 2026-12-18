# 0493 · Can we infer the count from all possible assignments?

[0491](../0491-fifteen-voices/) can often recover exact
assignments with a **known** count. Compare the evidence
for the two counts directly, paying attention to how many
ways each can arise. All groups, 0490's profile results
and the performance of both partitions at their true count
on these calls were available before this test. Use fresh
random samples from the same groups.

* Within a 15-call set remove additive call-specific offsets
  from the 105 pair similarities and rescale to RMS one as
  in 0491. For each possible partition make a zero-one
  indicator for pairs joined, subtract its mean and rescale
  to unit Euclidean norm. Use the dot product as the score.
* Average exp(8 × score) over **all** partitions per count.
  Higher log average wins. This is a simple model with
  common concentration on a sphere of fixed radius. At 8
  the best solutions should get appreciable weight without
  making other assignments negligible. Show 4 and 16, and
  the highest score alone. Full unweighted sound is primary.
* On 1,000 independent draws per count per date as in
  0490, require at least 65% balanced accuracy with ≥55%
  on each count and above duration and level in each
  species. Evaluate accuracy separately by count, within
  date ROC area and exact simultaneous recovery of both
  count and membership. Repeat after shuffling identities,
  within recording and for uneven 3/5/7 vs 1/2/3/4/5.
  Uneven membership is impossible for either model.
* Fit a count rule on the other species as in 0490. Use
  log evidence at 4, 8 and 16, maximum score and gap to
  second place for each count, ten features in all.
  Also combine with the 24 features of 0490 and compare
  with 0490 alone. Evaluate on the same draws.
* Confirm summation against brute-force enumeration and
  constant-score cases before reporting. Average dates or
  recording groups equally within sites and sites equally.
  All sets are artificial and repeatedly reuse calls.
