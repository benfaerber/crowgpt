# 0492 · Voices across sessions

The 0491 groups mix calls within the same date or recording
group. Will the method still sort **all 15 calls** if every
identity occurs in different sessions? We inspected the
available sample sizes and 0430, 0442, 0445 and 0491 scores
before choosing this test.

For three identities use three calls each in the earlier
recording and two each in the later. For five use two earlier
and one later. Use every date pair with this coverage. Sample
1,000 subsets each, choosing the roster uniformly among the
eligible identities, then the calls uniformly without replacement
within bird and date. T5 and T6 are recording groups of
jackdaws, with no assertion that the dates differ. The wild rook
labels here are nests. Average within date pair, then by site.

* **Primary** is 0491's whole-call comparison and exact
  solver seeing no dates. Report perfect solutions, adjusted
  Rand index and cross-session same-identity pair recall.
  Require at least 5% perfect for three and 1% for five and
  beat duration and level at both counts in both species.
  Show highest gap tenth within each comparison.
* **Secondary** give the solver the number of examples on
  each date, restricting the possible assignments. Compare
  this to simply providing the true groups separately on the
  two dates but leaving the correspondence unsolved. Then
  only the matching across the two dates is in question.
* For both solvers, count how often all calls were grouped
  correctly **within each date**, ignoring the correspondence.
  A uniform correspondence then gives a baseline for exact
  recovery of all identities by chance conditional on those
  successes. Show 75 ms, duration and level comparisons.
  Also hold rosters and all within-session groups fixed, and
  reassign the corresponding identities between days when
  all identities were selected every time. Report the ranks
  of exact recovery over all those permutations.

Recordings, birds and dates recur throughout this work.
Position can generalize across dates for a nest. The known
number and exact balance of contributions are unusually
strong clues.
