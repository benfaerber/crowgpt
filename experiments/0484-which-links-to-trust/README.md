# 0484 · Which links to trust

**39 of 48** correct when keeping the four strongest predicted
transitions per bird. The same selection by raw wait rate among
the proposed links does just as well. Keep only the two strongest
by score loss and **23 of 24** are correct. Even listener 11,
with only two of ten right, has those two at the top.

[Plan](PLAN.md) · [analysis](link_margin.py) · [all alternatives](results.json).
Run `python run.py` after [0477](../0477-the-erased-calendar)
with SciPy, NumPy and Numba. These are the same 12 trained zebra
finches and the same retrospective questions about their calendars.

## The test

1. Run the fixed order rule of 0477 on each anonymous table.
2. Take one proposed transition. Find the best order **forbidding**
   that directed link. The loss in score is its margin. Repeat
   for every transition. This calculation uses no dates, call
   names, trial counts or other birds.
3. Rank the predicted links by margin. Resolve ties at 12 decimal
   places by the earlier position on the inferred path. Only then
   look up the answer key. In the results each of the alternative
   orders is indexed by zero-based positions in the prediction.
   The prediction itself is expressed as one-based true positions.

All possibilities were evaluated. The code records the strongest
alternative for every forbidden link on a single pass. The tests
compare it to a direct enumeration for sizes 2 to 7. The
competition can be far from local. Several links can have the
same margin if a single alternative displaces all of them.

## How informative?

| Rank the proposed links by | Two per bird | Four per bird | Top 48 pooled | Within-bird concordance |
|---|---:|---:|---:|---:|
| Score loss | **23/24** | **39/48** | **45/48** | 77.2% |
| Raw wait rate in that cell | 19/24 | **39/48** | 34/48 | 74.3% |
| Wait rate minus row average | 19/24 | 35/48 | 37/48 | 61.0% |

All 119 predictions together gave **79** correct. Keeping four
per bird by margin leaves 40 correct out of 71 others. Within
the ten birds with successes and mistakes, count how often a
success ranked above a mistake, giving ties half and listeners
equal weight. This is the concordance in the table. The pooled
selection omits listener 11 entirely. The three pooled misses
belong to listeners 2, 6 and 9. There is no tie at the pooled
cutoff. The only error in the two-per-bird selection was the
second link by margin for listener 10.

| Position by decreasing margin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Right | 12 | 11 | 9 | 7 | 7 | 7 | 7 | 7 | 8 | 4 |
| Available | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 11 |

For the fixed four-per-listener comparison, uniformly reallocating
each bird's successes over its own links gives an expected 31.91
and a 0.00154 tail for 39 or more. Computed by convolving 12
hypergeometric distributions. This is a descriptive reference.
Path errors tend to come in groups, and links are dependent.
Across the full set the immediate-only and primary decoders agree
on 70 links, of which 56 are correct. Of the other 49, 23 are
correct in the primary prediction.

## What changed

The answer for a particular bird can be more informative than
the accuracy of its whole inferred order suggests. Show a link's
best competing order alongside the prediction and give the user
access to the weak links too. These margins have no probability
calibration and need testing on new sequences.
