# 0370 · Do the calls of two birds change together?

Compare two events of the form A followed by B with **the same
ordered two birds in the same recording**. If A changes, does B
change in the same direction? Holding these identities fixed removes
a stable difference between their voices. The 0352 opener study
tested *which* other bird called. It did not compare acoustic changes
on both sides. We have also seen duration against lag in 0367.
This follow-up is exploratory.

## Sample

Use the 24 original audio files of 0356. Run the fixed analysis again
on the 11 additional files of 0358 when available, keeping the two
sets separate. The first analysis is in development. The second
uses the same roster and observer on different days. No fitting.
Use 0343's named non-song calls of 80–2,000 ms with a clear margin
of 50 ms. Take every pair of eligible calls from different birds
that are consecutive in the complete annotation and have a silent
gap from 50 to 500 ms inclusive. Compare any two such events at
least five seconds apart, keeping the ordered pair and file fixed.

## Two primary measurements

1. **Duration.** When A's call is longer, is B's call longer?
2. **Spectral detail.** Select the highest-energy microphone in
   300–10,000 Hz among the first four. Drop 20 ms from both edges,
   take 32 ms Hann-windowed spectra in 5 ms steps and keep
   500–6,000 Hz at linear 31.25 Hz spacing. Summarize with mean
   power, in dB relative to the largest value with a −45 dB floor.
   Remove a smooth spectral envelope (Gaussian standard deviation
   156.25 Hz), then scale the residual to unit length. Score whether
   the change in A's vector and change in B's vector have positive
   dot product. This is equivalent to asking whether the two real
   assignments have a lower sum of squared distances than swapping
   B's two calls.

Give a tie half credit. For each contrast use weight 1/(n−1)
for n eligible exchanges in its ordered pair and file, before
the five-second exclusion. Divide the weighted sum by the total
retained weight. A high score indicates parallel change. A low one
indicates change in opposite directions.

Generate 19,999 controls by independently circularly rotating B's
list of calls in each ordered pair and file against A's, including
zero shift. The five-second exclusion stays on the original
positions of A. Keep the serial order of B on the circle. Compare
the observed score to both tails, with plus-one correction, and
double the smaller probability. Correct the two tests by Holm.
Report the absolute scores and 95% intervals resampling dates
within each colony 20,000 times. Retain direction by colony.

Count a result as promising if at least 100 distinct contributing
exchanges from 10 ordered pairs and 6 dates give a departure of at
least 5 percentage points from chance in the same direction in
both colonies (magnitude applies to pooled), Holm p ≤ .05 and a
pooled date interval excluding 50%. Require the same direction and
a date interval excluding 50% for additional-recording support.
Shared triggers, shared bouts and context changes can defeat the
rotation control. There is reuse of calls and dependence across
strata. This can never alone establish imitation or intent.

## Controls and secondary measurements

Apply the same score to the smooth spectral envelope, received
level and fine structure from nearby unmarked gaps (as in 0343).
Reuse of an identical quiet gap can inflate the last score, so also
require distinct times for all four quiet clips. Compare the same
strongest mic within each caller across events. Repeat with gaps
of at least 150 ms, with five to sixty seconds between exchanges,
with a 60 s minimum separation, on documented mates, on other birds,
and requiring stable microphone arrival delays for each caller across
the two exchanges (0364 criteria, within 0.5 ms). Add a slower
comparison with 0.5–2 seconds after the preceding call and a
same-caller repetition check. Do not choose a feature based on
these rows. Any promising spectral result needs checks on shared
recording characteristics before acoustic matching is plausible.
