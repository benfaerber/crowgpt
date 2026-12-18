# 0493 · Can we infer the count from all possible assignments?

**The rule preferred three too often.** Without examples
to calibrate the comparison it got about 93–94% of trios
right and only 22–30% of groups of five. When trained
to interpret the two scores on the other species it
achieved **69.1% balanced accuracy** on jackdaws and
**68.0% on rook nests**. The gain depends on the calls
being shared equally among the birds.

[Plan](PLAN.md) · [Results](results.json) ·
[Known count](../0491-fifteen-voices/) ·
[Distance profiles](../0490-counting-across-species/)

## A direct comparison

For each shuffled set of 15 calls find how well each
possible grouping agrees with the sound. Turn the 105
pairwise distances into similarities, removing additive
offsets for individual calls and scaling to unit RMS as in
0491. A partition is a vector of 105 ones and zeros, one
where calls are grouped together. Subtract its mean and
scale it to Euclidean length one. Score with the dot
product, bounded above by √105.

Average exp(β × score) over the 126,126 possible divisions
into three groups, and separately over 1,401,400 divisions
into five. Use β = 8 as planned. A model assigning density
proportional to this exponential on the residual sphere
has the same normalization for every partition. Their
centered indicator vectors already lie in that subspace
because every call has the same number of same-group
partners. The sphere is an assumption, and the sound
features need not follow this model.

Reusing 0491's graph, multiply the weights of groups
within a partition and sum the weights of alternative
partitions. Choose the count with higher mean weight.
For membership choose its single best partition.

| Primary | Jackdaws | Rooks |
|---|---:|---:|
| Three correct | 93.0% | 94.2% |
| Five correct | 30.5% | 22.0% |
| Balanced accuracy | 61.7% | 58.1% |
| ROC area within recording group or date | .758 | .763 |
| Count and all memberships correct, three | 26.2% | 39.1% |
| Count and all memberships correct, five | 5.4% | 7.6% |

These are 1,000 new draws per count per date from
[0490's](../0490-counting-across-species/) same two
recording groups and six rook dates. Average within
recording group or date, then site, then species
separately. Duration and level alone give near chance
balanced accuracy, guessing three almost all the time.

## Train the final decision on the other species

Use the same logistic fit as 0490 on ten features, five
for each count. Take log mean weights at β of 4, 8 and
16, plus maximum dot product and its lead over the next
best. Compare against training only with 0490's profile
of relative distances, and with all 34 features together.

| Balanced accuracy | Jackdaws | Rooks |
|---|---:|---:|
| Direct at 4 | 57.7% | 54.5% |
| Direct at 16 | 63.3% | 60.5% |
| Highest score alone | 65.0% | 62.1% |
| Learned from partitions | **69.1%** | **68.0%** |
| Learned from profiles | 64.9% | 64.1% |
| Learned from both | 69.3% | 68.0% |

The last three methods see the same draws. With partitions
alone the sensitivities to three and five were 60.6% and
77.6% for jackdaws, 71.3% and 64.6% for rooks. Both
cleared 65% balanced accuracy, 55% on each count and both
controls. Count and all memberships were right for 22.2%
and 7.3% of jackdaw sets, 35.7% and 15.0% for rooks.
Restricting rook draws to a single file gave 68.7% count
accuracy. Randomizing labels before forming the sets gave
50.2% and 50.6%. For 3/5/7 calls versus 1/2/3/4/5 calls,
accuracy fell to 53.1% and 53.4% and neither set can be
partitioned correctly by an equal-size model.

Run `python run.py` with 0491 available. The calls are
selected, frequently reused sounds. Experts knew their
labels. This test cannot estimate the actual number of
animals within earshot or how animals estimate it.

**What changed.** Within this design a comparison can
rank the counts well and still have the wrong threshold.
Scoring every grouping makes the balance assumption
especially important.
