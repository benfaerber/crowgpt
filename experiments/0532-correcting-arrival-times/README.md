# 0532 · Correcting arrival times across groups

On the 768 development clips the best combination
increased caller attribution from **459 to 594 correct**
with fractional ties. Estimating four timing differences
alone captured most of this gain.

[Plan](PLAN.md) · [Fitted arrays and scores](results.json) · [Why calibrate](../0531-measuring-the-room/README.md)

### Development comparison

Use only 0531 development events. Fit each calibration
on clear calls in the other two groups, excluding any
other bird's mark within 10 ms. Score all 256 clips of
the test group. Use no body channel at inference.

Start with the ten offsets of peaks in the 500–10,000 Hz
mean phase correlations around expected delays. Solve
for relative channel timing by least squares. Also try
maximizing mean signed correlation on labeled calls by
adjusting offsets, positions, or both. Fit by bounded
optimization from smoothed to unsmoothed correlation
curves. Use cubic interpolation with its derivative.
The positions and offsets can compensate for one another.

| Score across ten mic pairs | Nominal | Peak offsets | Fitted offsets | Positions | Both |
|---|---:|---:|---:|---:|---:|
| 500–10,000 Hz | .374 | .634 | .647 | .655 | .661 |
| Same, ±2 samples | .591 | .753 | .757 | .745 | .757 |
| 500–5,000 Hz | .417 | .669 | .667 | .678 | .712 |

The fitted offset-only models put the front microphone
8.90–9.41 samples later than the rear, and the ceiling
10.86–11.33 later. These are **effective** offsets.
The joint fit can instead raise the estimated height of
the front microphone by 164–184 mm and that of the
ceiling by 163–175 mm. Neither fit identifies the actual
source of the discrepancy.

### What to try on new recordings

Joint calibration in 500–5,000 Hz with ±2 samples
gave 184.5/256, 216/256 and 193.5/256 (77.3% overall).
The peak-offset-only alternative gave 189, 213 and
182. With the joint rule, clips with another beak
within 100 mm of the caller scored 47.5/75, compared
to 546.5/693 at larger separations. Logs include
other bandwidths, reversing the lag sign and omitting
one microphone at a time. The method and settings were
selected after these comparisons. All clips reuse the
cohorts that motivated the correction.

Run `python run.py` after 0531. Tests check the
interpolation derivative by finite differences, signed
delays and recovery of synthetic offsets.

**What changed.** Freeze the joint fit and narrow-band
neighborhood rule for 0533. Use new audio to judge it.
