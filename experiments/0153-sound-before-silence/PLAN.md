# Can a listener hear an ending coming?

This is an exploratory extension of 0138, 0143 and 0147. We have already
studied these recordings. Write this protocol before measuring the new
features or viewing the new results.

On the 0147 split, use positions 3 through 6 in American Crow sequences.
Ask two questions at position k. Is k final? Among sequences with at
least k+1 notes, is k+1 final? The latter excludes the sound of the
final note itself. A final note is followed by at least 1.2 s below the
event gate. No following silence or future call measurements in inputs.
Eligibility and segmentation do see the whole recording.

At each position use the last three caws. Compare timing (including
ordinal, opening and recent intervals and slowing), then timing plus
energy and envelope, then add frequency content, harmonic regularity and
their changes. Use the first 120 ms of each call separately from the
whole-call view. Energy controls for the whole call include duration.
The four primary contrasts are the added spectral gain at the two times
and two prediction distances. Score paired log loss improvements with
equal weight for each recordist, bootstrap recordists, use two-sided
sign randomization on their mean differences and Holm across four.
Also report ranking, same-file and same-position checks, subgroups and
transfer. Separate level and envelope cues from spectral claims.

Use regularized logistic models, tune penalties only within development
data by recordist. Check stability using other previously decoded audio,
video and the cleaner 0147 subset. Use 0154 to test whether any effect
survives a different detector with prefix-only selection and 0155 to
look separately at observer-identified individuals. No causal, semantic
or individual recognition conclusions from pooled recordings.

## Sensitivity tests after the main result

Test a shallow nonlinear fit with 80 boosting steps, 7 leaves, learning
rate .05, L2=2 and no early stopping on the same train set. Report held-out
gain, including added sound vs envelope, without tuning on outcomes.
For the original linear models compare different runs from the same
file at the same ordinal with every corresponding interval within 50 ms.
Use matched clean third calls for the player, take at most one pair
per recordist, order by a hash without looking at model correctness.

After seeing a positive nonlinear estimate for the 120 ms current-caw
task, check whether including the current spectrum beats using only
earlier spectra. Use the same tree settings for the pulse data and check
transfer. Treat all tree results as exploratory.
