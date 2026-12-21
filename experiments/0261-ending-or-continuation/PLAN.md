# Is the third call about to be the last?

We have seen mean trajectories broken out by sequence size on
0257 and 0260. No blind replication claimed. To avoid giving the
model the answer, stop time at the instant the third call starts.
No features from call three or later. No information about how
much of the recording is left. All eligible sequences of three
or more, excluding no callers on the basis of prediction results.

## Primary test

Forecast whether the third call will be last, conditional on
survival to three. Train on 0257 and score on 0260. Compare a
logistic model with elapsed time as the only predictor to the
same model plus the most recent onset interval minus the first.
Standardize on training only. Use a quadratic in elapsed time to
protect against simple curvature, then add the signed change
linearly. L2 penalty with C=1. Give each training bird equal
weight and split that weight equally by file, then by sequence.
Scale weights to the number of training examples. In test use
the recording blocks of 0260, then files and sequences. Zero
intercept adjustment in transfer. Score the log probability of
the observed outcome, in bits. Require positive slope for change
and a positive gain with a two-sided 95% bootstrap interval
above zero on at least 30 test blocks. Report unadjusted accuracy,
ranking, calibration and base rates to check for a broken model.

## Checks and interpretation

Compare forecasts in the opposite direction and within population.
Decompose the change into gap and duration. Compare within the
same bird and file (same block in the wild) at similar mean
interval. Exclude very long pauses. Check at a later ordinal,
with longer guaranteed continuation, and backwards in time to
separate tempo from general estimation error. Look for evidence
of misspecification or differences between individual strategies.
These all use data already seen at least at the aggregate level.

Use a reliable signal as a candidate for an independent audio
forecast. Slowing preceding a stop could reflect physiology,
production costs, call selection or unobserved behavior.
Prediction is distinct from reaching an intended count or
communicating with another bird.
