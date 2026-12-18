# 0473 · A category order changes in the first fold

**Two independent fits agree with all 5,445 cells of the
released linear classifier after realigning one vocalizer.**
Reading every fold in the full-data order, as in the mapping
analysis, gives different results in 46 cells. This changes the
identity of some acoustic confusions. It leaves overall accuracy
unchanged.

[Plan](PLAN.md) · [counts](results.json) · [implementation](label_order.py).
Run `python run.py` with NumPy, SciPy and scikit-learn. The study
archive and provenance note are local, as in
[0469](../0469-decisions-on-the-last-day). No study program is run.
The spectrogram inputs, table and classifier script have identical
file hashes in all three tagged editions checked.

## A diagnostic that does not require fitting anything

Two classifiers evaluate the same 7,943 labeled examples, leaving
out one vocalizer at a time. For any vocalizer, the number of true
examples **per type** must agree. Sum the confusion matrices across
predicted classes. Only the first vocalizer fails this check.

| Order | First nine categories | True counts in those positions |
|---|---|---|
| Full data | AG DC NE TE WH DI SO TH TU | 13 42 55 13 9 8 56 5 0 |
| Training without bird 1 | DC TE AG DI NE TU WH SO TH | 42 13 13 8 55 0 9 56 5 |

The last two types are BE and LT in both, with no examples here.
The study computes the local class centroids in training-set
order, assigning indices for both actual and predicted types in
that order. It then stores each fold's counts and later sums
over folds. When the first bird is absent, the first occurrence
order changes. For example, **36 DC predictions as song** land
in the cell that would be read as **AG predictions as TH**.
Construct the permutation by class name, then apply it to **both**
axes of each fold before summing. Keep the original files untouched.

## Independent reconstruction

1. Take the first 40 of the 50 released spectrogram scores per
   example, in order. Infer contiguous vocalizer blocks from the
   45 validation sizes. Check all 495 class totals against the
   separate forest table. The boundaries are inferred from the
   release, with a strong independent check in the next step.
2. Use equal prior weights on the 11 classes. Fit the ten canonical
   directions on each training set, project and choose the nearest
   class mean. Also fit a separate SVD implementation of linear
   discriminant analysis. Predictions agree on **every example**.
   Both use the same published features and labels. This audit
   does not test the underlying recordings or feature extraction.
3. Compare the resulting counts in a fixed class order to each
   released table. With the mapping above **every cell agrees**.
   All 201 cases in the first fold belong to a type whose index
   changes. The first-fold total is unchanged, and so is the sum
   of its diagonal.

| Measure | Single order throughout | Realigned |
|---|---:|---:|
| Correct / all examples | 4,981 / 7,943 | 4,981 / 7,943 |
| Overall accuracy | 62.71% | 62.71% |
| Mean of 11 class recalls | 56.30% | 57.91% |
| AG recall | 170/262 | 172/233 |
| WH recall | 147/243 | 140/197 |
| Incorrect predictions within a functional family | 509 | 510 |

## What changed

Use class names to align folds. Some class-level rates change
substantially. Counting total errors among related types gives
almost the same answer. The effect on a two-dimensional distance
map needs a separate calculation.
