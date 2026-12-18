# 0475 · Align every map

**The acoustic and behavioral maps still correspond.** The strength
of that match depends on how shuffled labels are treated. With
corrected labels, 25,133 of 39,916,800 assignments matched the
observed fit or improved on it when given the same chance to align
the maps. Freezing the alignment chosen for the true labels gave
only 1,098.

[Plan](PLAN.md) · [numbers](results.json) · [analysis](refit.py).
Run `python run.py` in the environment for
[0474](../0474-two-maps-one-rule). The computations use the same
choices, acoustic inputs, historical map fitting and bootstrap draws.
The maps have 11 points each.

## Why refit?

The maps can be rotated or reflected freely. To ask if the labels
align, center and scale the two maps and find the best rotation or
reflection and relative scale. Now try all possible assignments of
labels to the points. Keeping the best fit for the original labels
gives those labels an advantage. Repeat the fit on every assignment
to compare the two geometries. This tests agreement between maps.
The question of whether either groups related calls tightly
[uses a different statistic](../0474-two-maps-one-rule).

For two centered matrices with unit Frobenius norm the best fit
has squared error one minus the squared sum of singular values of
their 2 × 2 cross product. That sum squared is the sum of squared
entries plus twice the absolute determinant. This permits exact
enumeration. Tests check against SciPy on every permutation of a
small example.

## Full-data comparison

Proportions below include the observed assignment and ties. The
rank column uses Spearman correlation between all 55 unique pairs
of unprojected distances, permuting category labels together on
both axes. Additive shifts leave it unchanged.

| Version | Frozen alignment | Refit | Rank correlation | Rank tail |
|---|---:|---:|---:|---:|
| Original | .0000290 | .0006342 | .323 | .01492 |
| Corrected class order | .0000275 | .0006296 | .344 | .00985 |
| Corrected, both shifted by own rule | .0000070 | .0001507 | .344 | .00985 |

These comparisons assume the 11 labels would be exchangeable if
the maps were unrelated. They need not be. For example song and
begging are unusual in their production as well as in their use.

## Reproduction and uncertainty

The authors' analysis makes 1,000 shuffled assignments in each
of 1,000 paired bootstrap samples and counts strictly closer fits.
Reproducing its 1,681 such comparisons in a million, then refitting
on those very same assignments, yields **20,941**. Its reported
relative reduction in mean squared error versus shuffled maps
changes from 69.7% to 45.1%. With the class correction, 758
becomes 10,679, and 72.1% becomes 48.4%.

The million comparisons reuse 1,000 pairs of maps and the same
observed data. The fractions describe the procedure. They are
neither a million independent observations nor the full-data
permutation probabilities above. On some resampled maps the
correspondence is weak. With corrected labels, the middle 95%
of within-draw refitted fractions runs from 0 to .077.

## What changed

The direct ranking and refitted maps support some shared structure
between sound and choices. Reproducing an unusually large reduction
in error requires a less competitive reference. Neither analysis
controls for which category the listener learned on earlier days.
