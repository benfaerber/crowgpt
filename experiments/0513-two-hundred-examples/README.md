# 0513 · A short rise on the microphones of wild crows

**The 12–23 Hz microphone envelope was 41% higher around the
start of selected adult calls than on their flanks.** It rose
on 34 of 41 recorder deployments. Excluding *all* deployments
in the longer recordings left a 45% rise on average across 33
deployments. This is a microphone effect. Only 0508–0511 test
its relationship with accelerometer data, on a single bird.

[Plan](PLAN.md) · [Results](results.json) · [The measure](../0512-the-other-nine-tags/README.md)

## Recovering onset labels

The example set contains five illustrations of each of 40
call classes, including 22 distinctive types, six durations
of caw and six durations each of louder and quieter grunts.
Its accompanying text says five seconds, but **all 200**
waveforms are 48,000 samples at 16 kHz. The time axes on the
illustrations agree with the three-second files.

Use the darker of the blue bars. Read the central contiguous
horizontal run with blue minus red >150 at y=29, mapping
x=50…298 to 0…3 s. Threshold 90 gave the same central edges
on every image. All midpoints were 1.5 s, estimated durations
73–919 ms, median 290 ms. One pixel is 12 ms. Durations generally
increase by ordinal class. Caws went from 218–290 ms in the
first bin to 581–605 ms in the last, with ties at some edges.
For 182/200, 700–3,200 Hz power was greater in the bar than
at the ends of the clip (first and last .4 s). Median +8.5 dB.

## The same sounds occur in both sets

Screen every clip in every one of the ten long recordings
by a normalized correlation of spectrograms in 10 ms frames
with five bands, subtracting a mean per band. At the best
match refine by waveform Pearson correlation (≥2.88 s).
Each of 30 resampled, shifted and gain-adjusted excerpts from
the original files was found within 11 microseconds of the
specified position. The weakest waveform match was .980.

| Clip in display order | Class | Mic | Start of clip, s | Waveform r | Onset difference |
|---|---|---:|---:|---:|---:|
| 53 | E47 | 5 | 3059.6982 | .99998 | +6.8 ms |
| 55 | E47 | 5 | 3060.8213 | .99509 | +.6 ms |
| 29 | E18 | 9 | 1004.3822 | .99402 | +27.1 ms |

Compare to the nearest positive mark in the long recording.
All deployment codes agree and every third of these matches
correlated above .99. The largest of the other 1,997 candidate
correlations was .214. The screen tests one candidate per
clip per hour and can miss poor copies. Also check all 19,900
pairs of examples with ≥1 s shared. Only 53 and 55 matched
over .80, at 1.1230625 s separation (r=.996). These illustrate
**two different calls in the same run**.

## The test fixed in 0512

Measure 12–23 Hz RMS in 20 ms bins, taking the difference of
mean logs between [−40,+100) ms relative to the marked start
and its two flanks [−240,−100) and [+160,+300) ms. Average
within each deployment code then across deployments. Ratios
are exponentiated log differences in amplitude. For each
randomization displace every example of a given deployment
together, independently by deployment. Draw uniformly among
17 displacements from −.8 to +.8 s. The tail includes the
observation and uses a local stationarity assumption.

| Set | Clips | Deployments | Above one | Ratio | Tail / 100,000 |
|---|---:|---:|---:|---:|---:|
| All | 200 | 41 | 34 | **1.412** | 1 |
| No deployment in 0508 audio | 159 | 33 | 28 | **1.453** | 1 |
| Shared deployments | 41 | 8 | 6 | 1.254 | 4,098 |
| Season one | 75 | 13 | 13 | 1.713 | 1 |
| Season two | 75 | 18 | 14 | 1.299 | 380 |
| Season three | 50 | 10 | 7 | 1.276 | 1,566 |
| Caws | 30 | 22 | 18 | 1.717 | 6 |
| Distinctive types | 110 | 33 | 25 | 1.465 | 3 |
| Louder grunts | 30 | 20 | 10 | 1.082 | 22,189 |
| Quieter grunts | 30 | 21 | 14 | 1.297 | 3,240 |

Weighting by 22 group-site codes gives 1.430, 18/22 positive.
Moving the window −60…+60 ms gives 1.139–1.441 (near-edge
shifts limited to complete windows). 1–10 Hz gave 1.024,
25–50 Hz gave 1.333 and 700–3,200 Hz gave 1.984. Whole-clip
peaks are at full scale to within one PCM step. Whole-clip
12–23 Hz RMS ranged from 1.2 to 496 steps (median 41).

These are selected examples of calls attributed to the
wearer in a study with automated detection and assignments.
They come from the same research program. Every clip was
cut around a call. Other motion, nearby sounds, processing
and edge effects could contribute to the signal. The
subgroups reuse calls. The failed test in 0512 involved
a different selection of marks. This does not identify a
speaker or demonstrate production of a low-frequency signal
addressed to another animal.

Run `python run.py` after 0512 with Pillow in addition to
the earlier packages. The local example directory contains
a manifest, audio, and the timing illustrations. Correlations
are cached in the ignored experiment directory.

**What changed.** Treat the 12–23 Hz rise as a repeatable
measurement in these examples. Test the effect of clipping,
normalization, centering and the timing of audible energy
before interpreting it as movement.
