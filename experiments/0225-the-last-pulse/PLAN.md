# Can a listener locate the end from an individual pulse?

The inter-pulse gap immediately before the final detected pulse looked
shorter in part of 0216. Compare the final pulse with the penultimate
pulse *within* every development train, using only gaps already
elapsed and the waveform through 23 ms after each peak. Try features
for power, width, delivery of energy across frequency and time,
typical pitch bands and pulse-to-pulse similarity. Changes are
relative to three preceding pulses within each train. Time, total
length, position and information about what comes after are forbidden
as predictors. Offline selection of the trains and initial peak
times uses the full clip. Interpret the task as a comparison of two
positions of a known train only.

Fit a regularized linear ranker on the 0216 development dates. Freeze
the feature set and model before evaluating on the remaining dates,
0218 qualifying American Crow examples and 0223 clear candidates.
Primary endpoint per group is mean final versus penultimate
within-train ranking, ties split. Require average above chance in
each of the three groups with Holm-adjusted one-sided cluster
sign-flip p below .05 for a transferable result. Individual feature
and subgroup results are diagnostic. Check performance one pulse
earlier and against other internal pulses. Use time-reversed and
synthetic null checks to investigate edge selection. If successful
the next step is a detector with eligibility computed from the
prefix only and a label derived from a separate future window.

## Freeze after the 26 development files

Twenty features from shape.py, including powers, two widths, timing
asymmetry, elapsed gap and its previous change, upper-band and
dominant frequency, spectral energy distribution and dissimilarity.
Fit opposite final-minus-penultimate vectors, scaled by RMS, using
L2 logistic regression with C=0.1, no intercept and equal total
weight per date. Fix these weights for all checks. Repeat with time
features alone and all remaining features. Use the exact same ranker
at the opposite end by presenting the whole signal backwards, and
with constant-rate copies of the middle pulse varying only in gain.
A final pulse may differ because the next sound begins, because of
detection thresholds or because a bout is cut. A strong result in a
single named group would require independent tests of those accounts.
