# What can a listener predict at each onset?

Exploratory follow-up after finding one early exchange. Separate the number
of notes to come from their timing. Use the two individuals named in 0140,
for whom we also have many solo examples in 0139. Use only onset intervals
already audible at caw 2, 3 or 4. No final duration, trailing gap or energy.
Limit to 2–5 detected solo notes. These are selected recordings.

* Estimate the exact count distribution with logistic regression (standardize
  within the training data, C=.1) against that individual's empirical
  remaining count distribution. Log score in bits and exact accuracy.
* Conditional on another note, predict its onset by repeating the last
  interval. Compare absolute error with using that bird's median interval
  at this position. Report absolute error and proportion within 100 ms.
* Train separately by bird leaving each whole date out and score all eligible
  solo recordings, resampling dates to describe uncertainty in paired gains.
  Apply the same trained-on-solos procedure separately to the clear matched
  pair exchanges of 0150. Require that B has yet to enter. Entry itself
  is never a model input. Examine 0150 example 12 as illustration only.

The two clocks may be predictable to different degrees. This tests what
information is available. It cannot establish which cues a bird uses.

## Follow-ups after first fit

One 13.41 s interval heavily affects the means. Repeat without any clip
containing an onset gap beyond 1.5 s (sensitivity only). Report median
absolute errors as well. Check repeating the latest interval against the
training position median on 0147 American Crow test runs, by recordist.
Also estimate the 95th percentile of next interval and of next interval
minus last interval on the training set. Test an end detector that waits
that long (absolute or added to last interval) after each onset. Measure
false stops on continuing runs and delay on actual stops. This is a
timing-only diagnostic assuming known onsets and segmented runs.

Place B relative to a hypothetical further A beat (last interval repeated)
in 0150's clear matched examples. Keep a 100 ms margin. This is a timing
reference and cannot show that a bird expected that beat.
