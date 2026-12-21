# 0158 · How much variability can a second source create?

**The score rises when the dominant source switches.** We saw little
evidence of the same increase when another source was merely nearby.
Controlled mixes showed that changing the sound reaching a microphone
can change the score while the focal bird's recording stays identical.

[Plan](PLAN.md) · [Stereo and activity](archive.json) · [Matching and pauses](robust.json) · [Mixtures](results.json) · [Playback and reproduction](../0156-solo-and-exchange/README.md)

## Natural stereo recordings

Use 0151 spatial signatures and the original 0154 American Crow pulse
triplets. At 90 ms after each onset require exactly one dominant stream
with a 110–780 ms event and purity at least −3.5 dB. Of 3,164 qualifying
triplets, 170 switch streams. Average the difference within each recording,
then within recordist, and bootstrap recordists 5,000 times. Intervals
are exploratory 95% ranges. Splits reuse previous recordist partitions.

| Comparison | Recordists with both in a file | Difference | 95% interval |
|---|---:|---:|---:|
| Switch versus stable | 39 | +0.227 | +0.124 to +0.357 |
| Closest disjoint pair per file | 39 | +0.193 | +0.054 to +0.346 |
| Also require close timing, levels and position | 21 | +0.175 | −0.041 to +0.439 |
| Stable with second stream within 2 s outside versus absent | 61 | −0.033 | −0.098 to +0.030 |
| Stable with second stream inside versus absent | 26 | +0.082 | −0.054 to +0.224 |

In the first row 61 recordings contributed. Mean scores were 0.527
stable and 0.755 switched. 29 of 39 recordists showed increases.
Development and test differences were +0.227 and +0.228. Switched
triplets also had wider peak ranges and more uneven timing. As a
follow-up, minimize squared standardized differences in peak range
(3 dB), interval unevenness (120 ms), mean peak (6 dB), average
interval (120 ms) and ordinal capped at eight (two positions).
The tighter match requires every difference within these limits.
Its median recordist difference was just +0.024. The arrays in
robust.json give the shape score followed by those five measures.

Selection requires spatial separation and can miss overlaps. The
same bird moving, reflections and unrelated sounds can qualify.
A switch is evidence about a recording. It cannot identify two birds.

## Concurrent versus nearby sound

Use the existing 0109 classifier on 0119 three-second windows. Require
American Crow score at least 0.25 in each window containing a pulse
at +80 ms. Compare a maximum several-bird score of at least 0.924
with one below 0.583. Also compare the nearest nonoverlapping window
before or after the triple when that window has crow evidence. Use
the same within-file and recordist weighting.

| Window | Recordists | Difference | 95% interval |
|---|---:|---:|---:|
| During the pulses | 412 | +0.049 | +0.029 to +0.069 |
| Before | 332 | −0.009 | −0.033 to +0.012 |
| After | 333 | +0.013 | −0.007 to +0.031 |

The concurrent classifier hears the same sounds as the variation
measure. Restricting current sound to low crowd scores gives an
exploratory decrease after high prior activity (−0.040, −0.074 to
−0.008). Neither split alone resolved that decrease. Filtering on
current activity can itself bias the comparison.

## A controlled change to the waveform

Use 288 trains from 12 named Hooded Crows on 155 dates in 0139 with
3–5 notes and first two intervals at most 1.1 s. For each, draw a
different named bird from a different date, peak normalize both and
offset the second onset train by up to 320 ms either way. Keep 400 ms
of available leading audio and up to 850 ms from onset three. Mixtures
can include backgrounds and further calls. These are engineering checks.
Source recordings recur. Intervals resample mean changes by focal date.

At fixed 0139 starts, mean variation was 0.449 alone, 0.471 at quarter
peak, 0.563 at half, and 0.695 at equal peaks. The equal mix increased
the score in 196 trials. Delaying the added recording until after all
measured windows reproduced the original scores exactly. Replacing the
third feature row with one from a different bird versus the same bird
on another date gave +0.020 (−0.013 to +0.051).

| Equal peak comparison | Pairs | Original mean | Mix mean | Date-weighted difference and interval |
|---|---:|---:|---:|---:|
| Original 0139 starts | 288 | 0.449 | 0.695 | +0.252 (+0.198 to +0.306) |
| Freeze starts detected on original by 0143 | 265 | 0.687 | 0.767 | +0.087 (−0.001 to +0.171) |
| First eligible triple detected in each | 230 | 0.656 | 0.723 | +0.072 (−0.006 to +0.145) |
| Recover all three starts within 100 ms in both | 94 | 0.649 | 0.623 | −0.012 (−0.113 to +0.091) |

The detector checks use +20 to +140 ms. The first eligible triple
must end between 100 ms before the first marked onset and 150 ms
after the third. Counts, selected calls and alignment all change.
We cannot infer how much of the natural result is due to mixing.

## Return to the pause association

Use 0154 test recordings with 0119 coverage. Apply original development
quartiles of the latest pulse's deviation from its two predecessors.
Weight by inverse recordist frequency within the sample. A pause is no
new detected onset within 1.3 s. These are descriptive rates and the
screens can include sound after the decision.

| Screen | Decisions | Lowest | Second | Third | Highest |
|---|---:|---:|---:|---:|---:|
| All covered | 30,343 | 40.8% | 36.6% | 31.5% | 27.9% |
| Low crowd score | 19,813 | 40.9% | 36.4% | 33.5% | 30.6% |
| Crow score ≥0.8 | 20,696 | 35.2% | 31.5% | 28.3% | 27.6% |
| Strong crow and low crowd | 13,296 | 34.7% | 31.4% | 31.4% | 30.4% |
| Also other score <0.1 | 12,573 | 34.0% | 31.5% | 30.0% | 32.6% |

Within files in the last subset, the highest minus lowest difference
averaged −2.3 percentage points across 249 recordists (−6.6 to +2.1).
These filters change the sample and cannot demonstrate mediation. No
adjustment for multiple testing was made.

**What changed.** Flag source switches before interpreting pulse variation.
Keep the pause association as a detector-specific observation. For a
behavioral test, follow a verified individual through a partner's entry
and measure calls that are clear of the partner's sound.
