# 0477 · The erased calendar

**79 of 119 consecutive training transitions recovered from the
birds' mistakes.** Random orders would average 10.9. With no
dates, counts, audio, names, or training data from another bird,
the highest-scoring order matched two entire 11-task sequences.
Ten sequences contained errors. The result is about the persistence
of learned responses to calls in a trained discrimination task.

[Plan](PLAN.md) · [every listener](results.json) ·
[date-free decoder](from_errors.py) · [evaluation](erased.py).
This is a retrospective analysis. The earlier experiments showed an
effect of recent rewards and we had seen the real schedules.
The scoring rule was fixed before testing the reconstruction.

## How to hide the dates

For one bird, form a square table. Each row represents a task in
which one call type could earn food. Columns represent call types
the bird heard. The only input to the primary procedure is the
fraction of trials the bird waited out in each **unrewarded**
cell on the last date of that task. The diagonal is blank.
Apply a random permutation to the rows and the same permutation
to the columns. Thus a row can be paired with the corresponding
call type, without knowing its name or position in time.

The study provides final days for 11 types in eleven listeners
and 10 in one listener. Drop the extra column for that listener.
We use the selected final dates and trial filtering verified in
[0469](../0469-decisions-on-the-last-day). The inputs depend on
the study's decision to end a test on a particular day.

## One fixed rule

1. Subtract each row's mean across its unrewarded types.
2. Try a proposed order. For each row in the order, add the
   centered score of the previous task's type, half the score
   of the type two tasks back, one quarter three back and so on.
   The first row contributes zero.
3. Take the highest-scoring order. Check the dates in a
   separate pass. All twelve primary winners were unique.

This tries to put a call near a task in which the bird continued
waiting for it. See [0471](../0471-yesterdays-rule) for the
original time-course check. We enumerate every possibility,
39,916,800 for 11 tasks or 3,628,800 for 10. Prefix reuse only
saves repeated arithmetic. There is no model selection or
training in this rule.

## How much can be read back?

| Decoder | Consecutive links | Earlier/later pairs right | Whole calendars | Mean places off |
|---|---:|---:|---:|---:|
| Fixed rule | **79/119** | **523/650** | **2/12** | 1.72 |
| Symmetric error rates | 20 | 319 | 0 | 3.63 |
| Subtract mean rates from other boxes | 89 | 488 | 1 | 2.30 |
| Immediate predecessor only | 67 | 406 | 0 | 3.20 |

All twelve true orders are in the top 0.02% under the primary
score. That can coexist with mistakes. For instance one prediction
put 3 through 11 in perfect sequence but added 2 and 1 at the
end. Another recovered only two of ten links. The best two
predictions each placed 1 through 11 in exact order.

| Listener | Links right | True order's rank | Earlier/later pairs right |
|---|---:|---:|---:|
| 1 | 10/10 | 1 | 55/55 |
| 2 | 7/9 | 8 | 40/45 |
| 3 | 8/10 | 46 | 36/55 |
| 4 | 10/10 | 1 | 55/55 |
| 5 | 8/10 | 11 | 46/55 |
| 6 | 5/10 | 12 | 36/55 |
| 7 | 6/10 | 7,737 | 39/55 |
| 8 | 3/10 | 823 | 35/55 |
| 9 | 8/10 | 21 | 39/55 |
| 10 | 5/10 | 16 | 52/55 |
| 11 | 2/10 | 3,294 | 36/55 |
| 12 | 7/10 | 4 | 54/55 |

Symmetrizing by averaging the two directions of each confusion
keeps some information about neighbors but loses the overall
arrow of time. Subtracting expected rates from other boxes
improves links and hurts global order. No single variant wins
on all measures.

## What is chance?

For a fixed guess of n tasks, any one of its directed links has
probability 1/n in a uniform random order. To get the complete
distribution, choosing j required links collapses them into blocks,
leaving (n−j)! possible orders. Inclusion-exclusion counts exact
matches. Convolving the distributions across listeners gives a
reference tail of about 4.5 × 10⁻⁴² at 79 links. This is a
**combinatorial benchmark** assuming independent uniform schedules.
It is inappropriate as a population p-value. There are only 12
listeners, the schedules may be constrained, and the same archive
inspired the scoring rule. The number of orders searched adds no
independent biological observations.

## Reuse

Run `python run.py` with NumPy and Numba after 0469. To decode
a custom matrix using only those two packages, make the present
directory importable and call the following function. Inputs have
2 to 11 rows and columns. An exhaustive search grows factorially.

```python
from from_errors import decode

result = decode([[0, .1, .1], [.9, 0, .1], [.2, .9, 0]])
print(result["order"])  # zero-based row indices
```

## What changed

The asymmetric error table in this task carries enough temporal
information to reconstruct substantial parts of the training
calendar. Any attempt to read that table as a map of similarity
should model training history. No natural utterance has been
translated, and a new cohort would be valuable.
