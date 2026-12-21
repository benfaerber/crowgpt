# Can we forecast the second onset in time to be useful?

Use 0143 trailing onsets after 1.2 s with no detection. Allow a full
lookback and 1.3 s follow-up, without requiring another pulse, species
evidence at the decision or a second complete train. Test American Crow
recordings on the original recordist partition and transfer to Common
Raven recordings by recordists outside the training set.

After a confirmed onset, look for a fall of at least 10 dB from the
running peak for three successive envelope frames (earliest decision at
frame 14, stop looking after 70 frames). Include 52 ms of raw support
for each envelope frame. Predict the next onset by adding one constant
delay to this decision. Choose that delay on development to maximize
hits with absolute error at most 100 ms and at least 100 ms of actual
warning. Compare to the best fixed time after onset under the same
loss, which can issue at 142 ms. Also compare to copying an earlier
opening interval when available. Treat late decisions and failures to
trigger as misses. Report the fraction of all trials that continue at
260–1100 ms, precision and conditional hit rates. Recordings contain
non-call sounds. Repeat with alternative drop thresholds, other
species and an independent target detector. Validate prefix invariance.
The original selected 0165 episodes are a motivation, not a sampling rule.
