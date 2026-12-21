# Frozen acoustic comparison

The first five edges can be located in 291 of 308 exports using
the rule below, 277 within 30 ms of the full alignment. Fourteen
are early. None is over 10 ms late compared with that estimate.
These comparisons use the original registration check and precede
any forecast scores.

Use the first local maximum in a ±1 s search around the 0268 clock
shift of zero. Look ahead 10 ms to identify a maximum. Require
at least 4 dB at each of the three onsets, 3 dB on average at the
first two offsets and 8 dB on average across the five edges.
The 400–5000 Hz filter is causal at the original sample rate.
The centered power window and the edge calculation need at most
another 105 ms. Use a fixed noise floor and truncate the original
decoded waveform at 120 ms into the estimated third sound.

## Fixed features

* Timing uses mean onset interval p, (p − .8) squared in seconds,
  second minus first interval, mean duration and duration change
  of the first two sounds. All times come from the table.
* Compare the first 120 ms of call three to the mean of the same
  portion of calls one and two. In each excerpt compute energy in
  400–5000 Hz from 25 ms frames stepped by 5 ms, summed in linear
  power before taking dB. Use level and late-minus-early level
  (second half of frames versus first). For the spectrum use
  power-weighted log frequency and spectral entropy. Also include
  cosine distance of the square roots of normalized spectra from
  those of the preceding two calls, averaged. Use 100 Hz bins.
  This is a small change model. No search for new pitches or more
  favorable windows on these data.

## Validation

One logistic model per feature set. Standardize with training means
and standard deviations under the same weights as the likelihood.
Clip z scores at ±3. Use L2 with C=.04 and training weights summing
to training sample size. Sort contributor hashes and assign cyclically
to six folds. Hold all folds fixed in leave-one-contributor checks.
Compare timing alone to timing plus all five acoustic measurements.
Bootstrap recordist means with the original fitted scores 20,000
times and also refit both models after deleting each recordist to
obtain a jackknife interval. Require both lower bounds above zero,
the coverage and censoring conditions in PLAN.md and a positive
difference over the subset within 30 ms of the full alignment.

Also examine adding level or spectrum alone to timing, the earlier
pace-only baseline, equal weight per example, the 0268 conservative
subset, and reference timing instead of estimated timing. Report
within-recording ranking where both outcomes occur. These are
diagnostics, not additional opportunities to pass the primary test.
The existence of an annotation after position three is the target.
Inspect call-like sound after apparent endings separately.
