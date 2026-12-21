# Which sound produced this event?

Use the isolated runs from 0206 to learn a detector of activity in
a stereo position, trained on other contributors. Use only acoustic
features. No absolute times, spacing, prior count, predicted timing,
names, observer terms, locations or species. A supervised detector
can learn that a loud call often leaves a ghost on the opposite
channel. Re-evaluate loose spatial weights with an absolute threshold
based on the loudness of known examples.

The primary application uses exemplars heard elsewhere in the
recording. Require at least two usable events per location more than
one second outside each target run. These automatic spatial labels
were derived from the whole original file. This is weaker than
knowing the source, but repeatable in a recording. Show same-clip
results as an optimistic comparison. Include one-track controls,
where there should be no other events. Train on controlled mixtures
using both modes of calibration plus solo clips, splitting by recordist.
Evaluate development with held-out folds. Use other dates/recordists
in half 1 for testing once choices are frozen. Test outcomes include
coverage of central intervals, all-onset precision and recall, fraction
of perfectly recovered pairs, and false trains in solos. Keep a false
duet target of at most 5% and maximum phase error of five points.
An error on a control refers to the original isolated timings. These
have not all been inspected and may miss calls.

## Frozen detector before testing half 1

Choose the activity probability above 0.5, averaged over four 10 ms
frames. Merge gaps shorter than 80 ms, accept 100–780 ms. Alternate
thresholds 0.25 and 0.75 show the error tradeoff. Outside examples
in 79 of 118 development files yielded 81.7% recall, 90.6% precision,
a 52.1% midpoint rate and 4 false trains in 158 solo excerpts under
four-fold group validation, the only threshold or level rule to
meet all targets. Compare with the original detector and loose
templates on the exact same files. No threshold retuning on half 1.
