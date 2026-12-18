# 0474 · Two maps, one rule

**The direction survives the label correction. The size of the
effect depends on how you draw the maps.** The birds' errors group
call types by functional family more consistently than the study's
linear sound classifier does. We can see that pattern directly in
the ordering of the distances. A precise multiplier for the effect
is harder to defend.

[Plan](PLAN.md) · [numbers](results.json) · [analysis](map_check.py).
Run `python run.py` with NumPy, SciPy, Numba and scikit-learn after
[0469](../0469-decisions-on-the-last-day).
[0473](../0473-the-first-held-out-bird) supplies the label check.
Study files and references stay with the local inputs.

## Reproduction

We used the same 73,329 final-day trials and 7,943 classifier
examples, the authors' ordering of the 12 listeners and 45
vocalizers, and ten seeded initializations of metric multidimensional
scaling with the historical stopping rule. No study programs were
executed. Each of 1,000 draws resamples listeners and vocalizers
separately with replacement. Each draw has 1,000 permutations of
the 11 types into one triple, three pairs and two singletons.

Q measures how far calls outside each family lie from its center
relative to members of that family. Use squared distances. Average
the two sets of means equally across families before dividing.
Singletons count in both averages and contribute zero within.

| Reproduction check | Choices | Sound |
|---|---:|---:|
| Original point Q | 32.196 | 11.587 |
| Bootstrap mean Q | 26.37 | 10.89 |
| Twice bootstrap SD | 17.738 | 3.133 |
| Random groupings exceeding Q | .0020 | .0374 |

All agree at the saved notebook's precision, including **992 of
1,000** draws with larger Q for choices. The article itself gives
slightly different rounded results. Resampling quantifies stability
for these observations and this classifier. The fractions of
positive differences below are descriptive bootstrap fractions.

## Where the asymmetry enters

Before making the maps, take log odds differences in bits and
average the two directions for each pair. For a choice, compare the
wait odds on the rewarded type with the odds on the foil. For the
classifier compare correct prediction odds with odds of a particular
error. The two tasks have very different base rates. To avoid zero
odds, follow the study's half-count rules.

The acoustic calculation adds a constant to every off-diagonal
distance, equal to the largest self-versus-alternatives log odds
contrast. The analogous line for behavior assigns a differently
capitalized variable and leaves the original in use. With all
data the two offsets are 7.79 and 2.72 respectively. Addition
preserves the rank order but can change the geometry of a fit.
There is no uniquely correct offset for these two different tasks.

## Same draws throughout

The first line reproduces the original. The rest use corrected
class labels. Columns are mean Q, their ratio, the number of
positive paired differences and the middle 95% of paired differences.

| Shift | Choices | Sound | Ratio | Positive / 1,000 | Difference interval |
|---|---:|---:|---:|---:|---:|
| Original | 26.37 | 10.89 | 2.42 | 992 | 2.13 to 36.49 |
| Sound only | 26.37 | 10.87 | 2.42 | 996 | 2.17 to 36.08 |
| Neither | 26.37 | 11.47 | 2.30 | 992 | 1.88 to 35.21 |
| Each map's own offset | 20.33 | 10.87 | 1.87 | 973 | −0.10 to 21.52 |
| Acoustic offset on both | 16.43 | 10.87 | 1.51 | 866 | −3.77 to 16.46 |
| Behavioral offset on both | 20.33 | 11.32 | 1.80 | 968 | −0.35 to 21.03 |
| Choices only | 20.33 | 11.47 | 1.77 | 965 | −0.61 to 21.37 |

No full-data symmetric dissimilarities were negative. Before shifting,
117 behavioral, 126 original acoustic and 62 corrected acoustic
resamples contained one or two negative pairs. We retained them to
match the original calculations. Follow-up checks using **zero as
a floor** or adding only enough to reach zero in each draw both
gave ratios of 2.30, with 990 and 991 positive draws respectively.

## How much does the projection matter?

With corrected classes, a common ordering, 64 new starts and
tighter convergence, full-data Q with each map's own offset is
26.89 vs 11.06 in two dimensions, 15.96 vs 10.42 in three,
11.19 vs 9.76 in five and 8.43 vs 8.31 in ten. With the acoustic
offset on both, the original ten-start fit even reverses the
two-dimensional point comparison (7.77 vs 11.14), while the new
solutions give 23.55 vs 11.06. The optimizer and dimensionality
are consequential.

A simpler check skips projection. Pick one of six pairs in a family
and one of 49 pairs across families. How often is the first closer?
**89.5%** for behavior vs **75.2%** for the corrected classifier.
In the resamples the means were 87.1% vs 74.3%, with the difference
positive 988 times and the middle 95% from +2.0 to +23.1 points.
This ordering survives any common monotonic transformation of the
off-diagonal distances within each data set. The raw mean gap
in bits goes the other way (0.96 vs 2.78). Absolute distances
depend on the tasks and their base rates.

## What changed

We can reproduce the original maps and show the main sensitivity
without relying on a visual impression. The ranking result favors
family grouping in the listeners relative to **one sound model**.
It does not eliminate acoustic explanations, or the training
history detected in [0471](../0471-yesterdays-rule). A separate
question is whether the maps align overall when the null maps
get the same fitting opportunity.
