# Decision before extracting pitch or evaluating scores

Use selection() in collection.py. It gives 97 recordings with an
affirmative review, 86 additional with a word for begging in the
recordist notes or call labels and 993 additional with at least
one other reviewed crow sound. Only the first 600 s are assessed.
Contributor strings are normalized, then hashed and assigned to
five folds. Remove the people behind the marked series and 0246
before evaluation. Drop repeat decodes by hash, retaining first by ID.
No information about the age of the actual caller is required.
Words in notes can include speculation, negation or another species.

## Primary

Use both the affirmative review and word groups. Treat them as
recording selection criteria only. Take the 0246 burst and run
locator, same 7 dB excess, frame count, widths, gaps and confidence,
omitting only the absolute −29 dB upper bound because input gains
differ. Fit the 0242 begging score on the other four contributor
folds for each fold of these data, no marked files. The largest
local 5-step logit on a 100 ms grid must be >0 near every burst
and >1 somewhere in a run. At least **five** measured bursts per
run, spacing in 245–420 Hz. Require end-to-start gaps ≤750 ms.
Order and score each run exactly as in 0246, then weight runs
equally within 30 s clusters, clusters within recordings, recordings
within contributors, and contributors equally. Test the later-higher
fraction against .5 one-sided by sign flips on contributor deviations
with the 0239 defaults. Require at least 15 contributors and p < .05.
Only this one endpoint is primary.

## Checks

Same settings on other recordings and in each group separately.
Report 3 instead of 5 bursts, gaps up to 1.5 s, removing the sound
gate, requiring overlap with a reviewed second, applying an analogous
generic crow gate, and requiring more evidence per burst. Measure
within-burst direction and inspect pitch ambiguity. Explore short,
sustained and louder calls. No claim of meaning, known sender or
population-wide coverage. A negative control file can contain
other unreviewed sounds. Review dates and recording lengths are
not randomized. The number of matching note pairs is never the
number of independent observations.
