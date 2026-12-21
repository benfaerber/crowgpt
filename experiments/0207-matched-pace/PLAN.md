# Preserve both sounds when the calls collide

0206 recovered 72% of known starts given a reference of both
voices, while still reporting 82% of intervening calls in the
central half even though the inputs were at 50%. The current
detector demands dominance. Try measuring the energy left after
subtracting the opposite sound using the channel phase and gain.
Use the same known isolated exemplars as 0206. Test common
directions for each frequency band and directions per frequency,
with and without a correction for measured leakage. Also try the
dominance detector without its purity check. Keep event duration
limits and the ±100 ms scoring rule.

Choose on contributor half 0. Aim for at least 80% recall with
85% precision, recovered central fraction within five points of the
input and a large count of completely correct recovered pairs.
Display all variants and choose transparently before running half 1.
A phase fraction near one half by itself can arise from false echoes.
Test the unmixed clips for spurious events on the opposite side.
Previously heard exemplars in real duets may not match these
sources as well as a recording of the very same notes. This is
a test of feasibility under favorable calibration.

## Frozen choice after half 0

Choose loose time-frequency assignment (spatial weights without
the event purity requirement) as the primary. It reached both
recall and precision goals with the lowest false-positive rate
on single tracks among methods that met the phase criterion.
Strong leakage correction and a geometric mean are close alternatives.
Even the best single-track error is large. Do not deploy on its own.
Run a further calibration using templates from a different part of
the recording before examining half 1.
