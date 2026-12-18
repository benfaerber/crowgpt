# 0458 · Are there three voices or five?

In 0449, the mean dissimilarity of call pairs worked well
on five versus one, and poorly on five versus three for
jackdaws. The nearest neighbor helped. What if we exploit
the known repetition pattern? This is an artificial, balanced
design with clean, attributed calls, not a test of how birds
estimate group size or of the full community in the recording.

## An absolute decision without a training set of groups

For each call, sort the 14 distances to other calls without
using the order of presentation. With five callers there are
two other calls from that bird, so we might see a jump
between neighbors two and three. With three there are four,
so look between neighbors four and five. Subtract the second
jump from the first, divide by the range among the 14, then
average the 15 votes. A positive total favors five voices,
a negative total three. Count ties as half.

* Primary distance is the **untrained full-call comparison**
  of 0445, using means and scales from the captive rooks.
  It gave strong results as a measure of diversity in the
  jackdaws and colony B. Colony A is still transferring.
  Show the captive-learned distance, the first 75 ms with
  both comparisons, duration and level alone, background
  and fixed microphones as in 0449.
* Use every group where at least five birds contributed five
  calls each. For **both** counts choose uniformly among
  the same eligible birds on the same day or recording group,
  then uniformly among the calls of each bird. Nest the three
  within the five and first three calls within each five.
  No calls are repeated inside a set. 1,000 draws per group.
  Repeat independently sampling the two sets, then with
  uneven counts of 3/5/7 vs 1/2/3/4/5 on birds with at
  least seven calls where feasible. Randomize assignments
  of those counts. Label ties and one-sided errors.
* Report balanced accuracy on **one set**, as well as the
  choice between the two sets. Target ≥65% balanced
  accuracy in each species with neither sensitivity below
  55%, beating both length and level. Compare seconds one
  might otherwise use for counting by reporting absolute
  decisions from length alone. Use equal weighting by group,
  then by colony. Re-evaluate within recording in wild
  rooks. Show the effect of scrambling call labels within
  eligible groups as a check for leakage.
* Repeat the single-set decision with average rank-neighbor
  overlap instead of gaps. For each call and its k closest
  neighbors, average how many of the other calls in this
  set of k+1 also choose one another within their top k
  (including the focal call), excluding self edges. Compare
  k=2 against k=4. This secondary method has no decision
  threshold fitted to the data.
* Finally test whether the right number coincides with the
  right membership. Report proportions of 2-nearest and
  4-nearest lists containing only calls of the same bird,
  and of sets where all 15 lists are perfect at the true
  k. Grouping can reflect recording conditions and bouts.
  No inferential tests treating draws as replicates.

We saw 0449 results on B and T5/T6 before this plan.
No 0458 grouping scores have been computed.
