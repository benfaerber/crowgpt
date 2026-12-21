# Does the sound improve the forecast after the third call starts?

Make a single primary comparison on the clock candidates from 0268.
The motivation is 0261 and the weak envelope effects in 0153–0154.
The table has been used for timing and sequence counts. We have
looked at alignment performance and available durations but have
not fit an acoustic ending predictor to these annotations.

## What information can enter?

The question is conditional on a known first onset, first two call
lengths, the first two onset intervals and reaching a third call.
Does sound up to 120 ms into the third call help predict a fourth
**annotated** call? The shortest annotated call in 0268 is 145 ms.
One case per export, using the first sequence only. A recording can
supply multiple exports. Choose a catalog match using only the first
two complete calls and the third onset. Keep the same unique-clock
rule as 0268. No matching on later calls or on how much audio is left.

A shift found from just the first sound sometimes jumps to another
loud call. In 28 of the 308 candidates the first-only estimate was
over a quarter second later than the all-call estimate. Use a
left-to-right search for the first local peak matching the first
five available edges. Never optimize across the rest of the file.
Specify the algorithm and model in LOCK.md before scoring. Check
whether the accepted shift agrees with retrospective estimates.
Verify the same features after erasing the later waveform and
withholding all later annotations. The recording has already been
selected by other people. This is a conditional forecast on
selected sequences, not a streaming field evaluation.

## Scoring

Compare a regularized logistic timing model with and without a small
set of acoustic changes, including the early sound of the third call.
Standardize only on training folds. Hold out entire recordists. Give
each recordist equal weight, then each recording and each export.
Primary outcome is the decrease in average negative log probability
in bits. Require a positive lower 95% bound by recordist, positive
gain for the subset where independently computed prefix alignment
agrees with retrospective placement within 30 ms, at least 40
recordists, and no failure of censoring checks. Report accuracy,
AUC, held-out coverage, recordings supporting within-file contrasts
and sensitivity to loudness alone and sound shape alone. Inspect
the effect of timing precision and any single dominant contributor.
Protect against calling a delay or a poor alignment a vocal cue.

Check how often the annotation boundary is supported by a gap in
the original recording. A missing fourth annotation need not mean
a period of silence. A gain would support a statistical cue to
annotation status. It would not identify which individual called,
a turn boundary, intent, or the next listener's behavior.
