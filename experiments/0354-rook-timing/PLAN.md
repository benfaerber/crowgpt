# 0354 · Can timing alone recognize a nesting female on another day?

A different study labels clean examples of a single call type from
nesting females. In two wild colonies, nest position identifies the
female. The calls were annotated opportunistically, following one
female at a time, dropping overlaps and poor sound. We have read the
study, counted calls and files per bird and seen the first and last
few lines. The authors already showed individual **acoustic** signatures.
Our new question concerns **inter-onset intervals** without access to
the sound, the duration, the channel or the nest map.

Do not try to recover mates or turn taking from these selections. They
do not contain the male partners and can omit other callers. The table
can still tell us whether one nesting female has a recognizable tempo.

## Primary

Keep named wild birds in the two colonies with nest IDs, scoped to
colony. Order each file by onset. For the same caller in consecutive
annotations, use onset-to-onset intervals from 0.35 through 2 seconds.
Require at least three intervals for an eligible bird-day. Represent
that day by the median log interval. Within the same colony, when a
bird occurs on two eligible dates, is the median on the second date
nearer its own value on the first day than another bird's on that
day? Use both directions, absolute distances, half credit for ties.
Equal weight to alternatives, then distinct pairs of dates per bird,
then birds. Show how many individuals, dates and comparisons survive.
Also report the share of comparisons that use only one rival.

Assess with 19,999 permutations of entire bird-day profiles among
eligible birds on the same day, holding which birds were sampled on
which dates fixed. Recompute the whole average each time. For a lead
require at least 10 birds, rank above .6 and one-sided p <= .05.
Report A and B separately and pooled. Hold dates fixed for permutations.
Redraw focal birds as descriptive sensitivity only, since rivals are shared.

## Secondary checks

* Including gaps from 0.35 to 3 s. Excluding cases with >1.5 s.
* Median of interval minus preceding duration, measuring end to next
  start, and median duration of the preceding calls as separate signals.
* Compare only with rivals that were also measured on the other date
  and separately with rivals in the same nest cluster. Count what is left.
* Report results under a stricter five-interval minimum, removing the
  first interval in each run and using within-day mean log intervals.
* Describe whether the two colonies have enough labelled switches for
  the first-second and 2–12 s comparisons in 0353. These counts check
  feasibility only. A joint observation is not evidence of coordination.

Nest, microphone distance, repeated local events, selection, sampling
effort and calling context can all contribute to an apparent signature.
Timing discriminability would not imply that the birds rely on it.
