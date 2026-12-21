# Day two prediction

Frozen before reading the second recording's scores, energy, channel
diagnostics, spectrograms or tracking pitch. File lengths and the
common archive note were known, and blind feature extraction is in
progress. The test checks one pattern within these recordings.
Development involved looking for transitions in many ways on day
one. In particular there were several plausible terminal flourishes
and distinct sounds, but the two channels were identical and the
putative sources could not be separated. Alternating callers, edits,
multiple young and background calls all remain possible.

## Decision

In rapid runs of begging-like sounds the estimated harmonic spacing
tends to rise as the run progresses. Compare every pair of bursts
with valid estimates within each run. Count 1 if the later one has
higher spacing, 0 if lower, half if tied. Give runs equal weight
within activity clusters, then clusters equal weight. Do not average
all pairs together. Require at least **five** clusters, rank above
.5, and a one-sided p < .05 from sign flipping cluster ranks minus
.5. As in 0239 enumerate through 20 clusters, otherwise sample
250,000 flips with that fixed seed. This tests time-reversal
symmetry at the cluster level and assumes independent directions.
It does not test a population of birds. Report the simple sign
count, leave-one range and cluster bootstrap too. The only formal
test is day two with sequence.py defaults.

* Compute a 25 ms short-time spectrum every 5 ms. Sum power from
  1,100 up to 4,100 Hz, convert to dB and smooth at 15 ms. Interpolate
  a baseline through the 20th percentiles in adjacent 15 s blocks.
* Group frames >7 dB over baseline with consecutive time steps no
  greater than 60 ms. Require 95 ms to under 2 s of above-threshold
  frames, a peak below −29 dB on this scale (the loudest first-day
  calls have a distinct form) and a positive nearby 0242 score.
  Interpolate the 5-sample rolling maximum of its 450 ms window logits
  on the 100 ms grid to each frame. No 0110 detector.
* Estimate spacing as in 0250 from a harmonic comb at 180–600 Hz.
  Use the median over frames with a fit above .15 and frequency
  strictly between 245 and 420 Hz. Need at least five such frames.
  This measures a particular family of sounds, with octave risk.
* Split runs at end-to-start gaps over .75 s. Require five measured
  bursts and a peak nearby score >1 in that run. Split clusters at gaps
  over 30 s between qualifying runs. The first day has 132 bursts
  including 125 measured ones, in 12 runs in five clusters. Ranks
  average .669. Gap and run size choices were explored on day one.

## Checks, descriptive only

Use autocorrelation both in the comparable range and allowing
other octaves, score the two halves of each call separately and
measure earlier vs later call sets in Hz. Estimate level trends and
check level matching, spacing of adjacent and nonadjacent notes,
short vs long sounds, louder sounds, stricter confidence, discarding
the first and last note, tail and onset overlaps, circularly rotating
the pitches inside runs, different gap, onset and group-size
thresholds, slower runs and the duration and position of the unusual
long sounds. Inspect channels, low energy, other score activity
and candidate adult sequences separately. The background model and
pitch range should be questioned especially if the mix of sounds
changes overnight.

Source hashes at decision time

    4d9936f7f7c4c87e9ca1e3c75e3adc4cde7d6bc86281b1cd1fbb304763c7072d  sequence.py
    3c6a2a2927f4ce3bddaa79e8c7d3ca7e27b7ae90fa884cd819de1d9c93357090  micro.py
    b4ea8f59bddbd571e9c8d9cbdbb2c1000103e58ee1124e6fdeeec2943f243417  period.py
    cbce09677018f1987b925dad5947b263004e9d62b790e88233f0dc003de1e8c7  ../0250-at-bill-contact/warble.py
