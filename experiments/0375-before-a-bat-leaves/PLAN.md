# 0375 · Before a bat leaves

Can the sound at the **beginning** of a social interaction tell us
whether the addressed bat will leave? [The earlier test](../../batgpt/experiments/0006-behavior/README.md)
used automatic voice timings, finding little transferable signal.
Work on the full recordings has already reported prediction of
separation. Here we want generalization across both animals **and**
dates, compared within animal pair. This is a different estimand
from the earlier fitted forecast.

## Sample and scope

Use exactly the 1,715 interactions from the 267 mixed-outcome groups
in the supplied general-context extract. A group is the same caller,
recipient, calendar date, treatment and recording channel. Both
animals already present. One annotation per file. Stay versus
fly or crawl away, assigned from video. There are 1,339 stays and
376 departures, 104 days. The existing timing-only results, identities,
dates, treatment composition and action counts are known. No new audio
has been scored. Every file in these groups will be requested,
without listening or selecting by sound. Require complete valid input
for the main test, check against the original metadata and report lost
groups for any restriction. No training on other interactions.

## Main test

1. Starting with the first automatic voice onset in the annotated
   interval, read 250 ms at native rate, with one-based indices.
   Use the same 40-band, 500 Hz–50 kHz short-window log-mel features
   as the previous recipient test, pooled means and standard
   deviations after window RMS normalization. Use *only* that window
   in the primary score. No file length, metadata, later samples,
   original end time, timing labels after the start or identity.
2. Split the 104 dates into five contiguous blocks as evenly as
   possible, earliest longer. For each block and unordered pair of
   test animals exclude all dates in the block **and both animals
   in either role**, even on other dates. This cross-validation
   can use later training dates. Require at least 20 training
   groups. Also report training strictly on earlier blocks with
   the same exclusions for those supported.
3. For each group compute the mean feature vector of its departures
   minus that of its stays. Regress a constant one on these
   differences with no intercept. Give each training group one
   vote. Divide columns by their uncentered training RMS, with
   a 1e−8 floor. Ridge penalty 1 on squared coefficients with the
   *mean* squared loss. Apply coefficients to individual held-out
   windows. Within each test group compare every departure with
   every stay, count a tie half, average within that group and
   then give every group one vote. Also report scores by recipient,
   by caller and by date block.
4. Test the upper tail against 9,999 refits with random signs on
   the group differences, one shared sign per date for all animals
   and folds. Reverse the corresponding test contrasts too. This
   tests arbitrary reversal of the departure versus stay direction
   by date, with a symmetry assumption. Also perform 1,999 refits
   shuffling the departure labels among records in each group
   keeping its counts unchanged. Test both at .05. Report a
   20,000-draw interval over dates with predictions fixed, and a
   2,000-draw refitted date bootstrap with block assignment fixed.
   To call this a useful signal require at least 60% with both
   lower bounds above half, both null tests passed, a positive gain
   over timing with a paired fixed-score date interval excluding
   zero, and above half for each of the two most frequent recipients.
   Keep the primary result even if any check fails.

## Controls and diagnostics

- Same model on 13 automatic timing features from the first 250 ms
  as in the earlier study. Also on RMS, peak and variation in
  2 ms log levels. Include earlier timing plus these levels.
- Same spectral model on 100 ms before onset ending 20 ms clear of
  onset, restricted to available unvoiced intervals. Remove groups
  with only one outcome left. Compare the main model on the same
  rows. A strong pre-onset control weakens the case for a voice cue.
- Evaluate the full test scores on subsets with the caller coded
  as staying, later detected voice after the cutoff, at least
  another 250 ms in the annotation, fly-only versus stay and
  crawl-only versus stay. Recompute the eligible groups in each.
- As descriptive checks also fit at 40, 100 and 500 ms and the last
  annotated 250 ms. Longer windows, presence of later voice and
  end-alignment all use additional information. Compare the 250 ms
  model to leave-one-recipient-out with no use of the test pair
  on any date (already true in the primary analysis) by reporting
  scores with each recipient omitted from evaluation.

A positive result would be an association with the recorded outcome.
First movement has no independent timestamp and may already be audible.
It cannot establish a prediction made before movement, a request to
leave, the identity of every audible animal or a causal role for a
particular call. Shared enclosures, repeated animals, unequal sampling
and retrospective eligibility limit inference. No playback.
