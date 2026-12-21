# Is a voice signature stable across time?

The broad 0139 features weakly separated named birds on different dates.
Use acoustic hypotheses about periodicity and pitch stability. Learn
a classifier for the two named partners on pre-2026 dates. Hold back
the 2026 dates until selection is complete. Compare local periodic
structure with broad spectrum, tempo and background. Test transfer to
different contexts and other named birds of the same sex in matched
queries. Include a check on recording session and on identity proxies.
Names are observer attributions. The original pair and dates were
already used in 0139, so any results require additional material.

## Frozen features before pitch extraction

Use autocorrelation on a 48 ms window every 10 ms. Only the nine
loudest eligible frames of each call enter. Analyze 180–900 Hz as
candidate repetition rates. Save the peak autocorrelation, inferred
repetition rate, full lag profile, and a 250 Hz band spectral profile.
Median across calls after averaging frames and estimating variation.
Use the 0178 classifier, with C=.1 and standardization on training
data for every test. The main feature is the full autocorrelation
profile, and a combined acoustic model is a secondary check. Use all
0139 clips with detected notes in the named pair. Check against the
same-size 0139 voice and background representations. Auxiliary testing
will use new observer descriptions outside the curated 0139 set.
