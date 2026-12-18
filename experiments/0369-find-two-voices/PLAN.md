# 0369 · Can the listener find the overlaps on its own?

[0362](../0362-mixture-listener/README.md) got both names on 165 of
383 group labels with the true interval supplied. [0357](../0357-audio-confidence/README.md)
worked from continuous sound but tried only separate calls. Take
the harder task of detecting a two-name mark in a continuous recording
and naming **both** participants. We have seen development labels,
individual predictions and timing results. The additional recordings
are still being acquired. Fix this extension before scoring either
set under this rule.

## Data and targets

Use 0356's 24 files (four date folds) for development and the complete
0358 extension (all ten other dates) as the fixed transfer check.
These are the same birds in the same study. Files missing from these
two sets or from other years stay out. All audio time counts. The
primary targets are every strict two-name non-song group per 0360
lasting 160–2,000 ms, including those adjacent to other activity.
Report the subset with a 50 ms margin on both sides separately.
Remaining groups, including indistinct or longer choruses, count
against precision. This tests agreement with the marks.

A nomination earns one hit if its start is within **150 ms** of the
marked start, its interval covers at least **half the union** with the
reference, and **both names** match regardless of order. Match once
per reference and once per detection, in descending score order,
selecting by highest overlap then earliest mark before checking
names. Include false detections in denominators even in unchecked
stretches. No annotation times, names or contextual information
from the test recording may enter the prediction.

## Procedure

Train a temporal network on the 0356 spectra with labels for background,
single call, strict two-name group, other or uncertain group, unknown
individual and song, and two boundary channels for strict pairs.
Use patches sampled from the full recording, near events and near
two-name labels. Mask unchecked time. Share the detector across
colonies. Train on the three other folds for development and average
the four detectors for the additional dates. Save network outputs.

Propose events using the two-name posterior, edge peaks and length
limits. Use the 0362 mixed model on the highest-energy microphone
(up to four as in 0358), taking the two largest outputs. On a
development date use just its held-out fold. On additional dates
average the four frozen outputs. Also run the single-call model
for comparison. No partner labels, voice pairs, relative social
frequencies or name-specific parameters in the confidence rule.

Rank by **peak smoothed two-name probability times the product of
the top two mixed listener outputs**. The main operating point
retains the top four per recorded hour within colony, rounding up
once per colony, with a minimum of zero if nothing is found. Dates
need not contribute equally. Compare ranking by detection alone
and the two-name product from single-voice training. Also report
performance of the single-voice choices at the exact same positions
as the mixed choices. Report average precision (denominator all
reference events), recall, number with any correct name at matched
times, and relationship breakdowns. Describe errors. No tuning on
the additional recordings.

Count it as useful for finding examples if **at least 25% of the
retained intervals have both names right, at least 5% of all
reference intervals are recovered exactly, and there is a hit in
each colony**, on the additional audio. Report uncertainty conditional
on these fixed selections by resampling whole dates within colony.
Preserve the development and additional answers even if one fails.
A correct result would not show that the calls are directed at each
other, nor that we can reconstruct their individual waveforms.
