# After the primary

The primary passed. A fixed 500 ms thinning grid left only 11–14
uploaders and showed weaker values. There are two separable issues.
Adjacent audio windows overlap and some within-clip comparisons
reuse a handful of loud moments. No windows are treated as
independent in the original test. Does reducing the redundancy
while retaining clips show anything similar?

1. Within each clip pick a set of active and inactive windows
   separated by at least 500 ms each way, with no endpoint reused.
   Use repeated random greedy matching of eligible pairs, and a
   maximum-cardinality version with minimum total level difference.
   Use the original qualifying clips. Average within clip, then
   uploader once per estimate. Check the amount of support.
2. Test timing by moving the interval masks together relative to
   the score and recomputing matched ranks. The lag sweep in the
   main script suggested a broad positive region near zero. Sample
   circular displacements of at least 2 s in either direction from
   the reviewed region, using only observed audio. Pair availability
   changes, so assess common uploader coverage and conditional
   ranks. Treat this as a descriptive check on alignment.
3. Keep level tightly balanced through weighting in both directions
   and restricting to nearly equal levels. Match on the regular
   bands and generic activity jointly. Check whether intermediate
   peaks alone are informative relative to similarly spaced peaks
   shifted away from the midpoint. Compare the entire visible
   display dataset, across the two video collections separately
   and within the original human acoustic reviews. Inspect nearby
   ordinary calls with unusually high scores. Do not relabel a
   visual mark based on an attractive acoustic example.
4. Contrast age- and call-matched scores on individual recordings
   with the video comparison. Check for a sharp rise at an
   assumed threshold or an artifact of choosing 3 dB. The goal
   is to find a practical, interpretable cue and its failure modes.
   All additional checks are exploratory.
