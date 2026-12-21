# 0155 · Would a familiar voice help predict the ending?

**Adding acoustic detail did not give a reliable gain over bird, position
and rhythm in the two named Hooded Crows.** The experiment measures model
performance given the observer's attribution. It cannot test whether
the pair recognize one another.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0153-sound-before-silence/README.md) · [The original exchange](../0150-when-does-the-partner-enter/README.md)

## Solo recordings

Use the 236 recordings of Half Dome and Necklace from 0152. For each of
106 dates, fit only on solo recordings from other dates. Use positions
2–4 to predict stopping now. To predict one caw ahead use positions 2–3
and require another caw. The corpus is restricted to 2–5 detected events.
This creates a strong position effect. The same sequence can supply
multiple decisions. The 528 decisions come from 236 clips.

Use logistic regression with C=.03, one vote per decision and training-fold
standardization. Include bird and position indicators, opening and latest
intervals and changes. Add the last two notes' level and envelope, then
spectral features as in 0153. Count correct decisions at a .5 threshold.
The main metric is log score. Resample entire dates 5,000 times with
forecasts fixed. These intervals describe variation across the sampled
dates for this pair.

| Decision | Rhythm and identity | Add envelope | Add spectrum too | Spectral gain in bits, 95% interval |
|---|---:|---:|---:|---:|
| Final now, 120 ms | 376/528 | 374 | 375 | −.011 (−.046 to .022) |
| Final now, whole note | 376/528 | 360 | 374 | +.001 (−.031 to .031) |
| One left, 120 ms | 179/292 | 181 | 172 | −.057 (−.110 to −.008) |
| One left, whole note | 179/292 | 172 | 174 | −.040 (−.093 to .006) |

The whole-note stopping gain was +.011 bits for Half Dome and −.006
for Necklace. Excluding the clip containing a 13.41 s interval gave
−.002 bits overall. Richer models can overfit these small samples.

## The partner exchanges

Use only first 120 ms windows, ending before the reply in the clear
count-matched pair cases of 0150. Keep the same date exclusion and train
only on solos. At 38 decisions from 15 recordings on 13 dates, rhythm,
bird and position got 30 right. With envelope the model got 29, and
with spectrum 26. The small sample and manual timing limit inference.

In clip 12, after the first 120 ms of Half Dome's fourth note the model
with sound assigned a 69% probability of stopping. His fifth followed
anyway. The rhythm baseline here assigned 61% to stopping. These are
pooled binary models and differ from the bird-specific count estimator
in 0152. All three favor stopping. None of them observes what Necklace
could see or what she expected.

**What changed.** The earlier overlap remains an interesting example.
It offers no reliable evidence that the fourth caw announced a fifth.
Keep the rhythm baseline for the pair and retain the acoustic comparison
as a negative result.
