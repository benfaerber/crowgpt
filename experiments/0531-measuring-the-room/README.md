# 0531 · A timing discrepancy across three groups

The front and ceiling channels repeatedly peak later
than their nominal delays predict. This is large enough
to matter when assigning a voice to one of several birds
tracked by camera. The aim here is **diagnosis** on
development audio.

[Plan](PLAN.md) · [Scores, individual birds and pair delays](results.json)

### Predicting arrival times

Take the first 256 available calls per group in the
hash order of 0525. These are 768 labeled main events.
No file was missing in that selection. Use five measured
waveforms and each bird's mid-frame beak position.
Predict arrival differences by subtracting distances
to microphones and dividing by 343,000 mm/s. Each
sample spans about 14 mm of acoustic travel.

Demean each channel and pad by at least 256 samples.
Multiply each spectrum by the conjugate of its partner.
Take phase only, drop frequencies outside the band and
invert. Read the signed correlation at the expected lag
with linear interpolation, or use the peak within a
specified number of samples of the rounded prediction.
Mean across pairs, highest score wins. Split ties.
Uniform choice would get .278.

| Rule | A | B | C | Pooled |
|---|---:|---:|---:|---:|
| Nearest to loudest mic | .391 | .504 | .223 | .372 |
| 500–10,000 Hz | .406 | .391 | .324 | .374 |
| Same, wrong direction | .289 | .289 | .281 | .286 |
| Same, ±2 samples | .594 | .613 | .566 | .591 |
| Same, ±20 samples | .497 | .663 | .515 | .558 |
| 500–5,000 Hz, ±2 | .570 | .625 | .598 | .598 |
| 500–10,000 Hz, partial whitening, ±2 | .613 | .617 | .600 | .610 |

Partial whitening divides by magnitude to power .7.
Secondary results include first four microphones, other
bands and an unwhitened score. These are independent
implementations with explicit padding and bands.

### Where the timing goes wrong

Center the 500–10,000 Hz phase correlations on the
**labeled** bird's nominal delays. For each pair of
channels average over calls and find the largest peak
within 25 samples. Relative to the rear microphone,
the peaks for left, front, right and ceiling are later
by these numbers of samples. Negative means earlier.

| Group | Left | Front | Right | Ceiling |
|---|---:|---:|---:|---:|
| A | 1 | 9 | 1 | 11 |
| B | −4 | 10 | 1 | 12 |
| C | 1 | 6 | −2 | 9 |

This need not be a clock error. An offset in geometry
or a reflection can move the peak. Tests include a
five-channel synthetic signal with known arrival times.

Run `python run.py` with 0524's packages and the locally
verified WAV files. Only aggregate measurements go in
the tree. The local development file caches correlations,
locations and labels for 0532.

**What changed.** Try fitting effective delays to training
groups before assigning voices in other groups.
