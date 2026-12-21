# Analysis plan, written before extracting the calls

The unit is a train of loud, separated acoustic events in a species-positive recording.
The data give us no guarantee of one individual or of a behavioral meaning.
An endpoint is local, a pause on the order of a second, unlike 0119's 15 s cessation.

* Learn on the 50% of normalized American Crow recordist names in hash half 0.
  Reserve half 1 for one evaluation. Use only half 1 for transfer to six additional
  species (common raven, hooded, carrion and large-billed crows, rook, Eurasian jackdaw).
  Deduplicate decoded sound. No per-recording rows shared across splits.
* Primary outcome is which of the final two events ends a train of at least
  three. Infer from the audio of each event alone. Never feed gaps, position,
  background windows, file metadata or any next sound to the classifier.
  Use a linear model of pair differences. The second test uses a fixed short
  patch inside each event, excluding absolute level and duration.
* Third test, stronger prospective interpretation. Compare the **same ordinal**
  in two trains in one file, one ending there and the other continuing.
  Learn no new coefficients. A simple change over time within the train
  could explain either of the first two results by itself.
* Fourth test, do neighboring trains repeat the same number of events more
  than expected under random order within a file? Use files with >=4 trains.
  The null preserves the exact length histogram, including very common lengths.
* Equal weight to recordists. Two-sided sign randomization across recordists,
  bootstrap intervals and Holm adjustment across four American Crow tests.
  Report other species descriptively with counts. Freeze definitions and
  model on development data before opening the test split. Inspect matched
  levels, edge fades, low crowd, equal ordinal, early vs late within-train
  comparisons, sensitivity to segmentation and independent media as checks.
  No interpretation as words, planning, intention, or individual identity.

## Freeze before scoring half 1

The primary cohort uses libsndfile-readable recordings of 7–300 seconds.
The decoder rejected 6,398 of 30,440 candidates, including a large block of M4A.
Report exclusions. Use the same 19 dB gate in both halves, merge below
80 ms, separate at 850 ms, require 1.2 s live flanks, >=14 dB SNR proxy,
140–800 ms events and target detections throughout. Full and fixed patch
models use logistic regression through the origin, C=0.1 and equal total
weight per recordist. Fit on last versus penultimate only. Test all pairs
of unequal eligible trains for equal ordinal. The repeat test uses all
eligible trains in file order, with any unqualified stretches skipped.
Development looked positive for the first three, uncertain for repeats.
