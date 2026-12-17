# Audit of 0326

**Verdict: weakened.** The planned number is real and I got it again with my
own code. What it shows is that western and eastern crows call differently. It
does not show that neighbours sound alike: with both halves of the map
together, pairs under 5 km were no more alike than pairs 25 to 200 km apart.
The README's headline was changed to say so.

The code is in `audit/`. It shares no code with the experiment. It does start
from the same cached measurements, so the call finder itself was checked only
by eye and with a second pitch reading.

## 1. Order of events

`PLAN.md` was committed at 20:07 (8cefc26), the settings at 20:20, changes
after development at 20:45, 20:46 and 21:07, and the first held-out result at
21:12 (3886f92). The primary test and its bar did not change. The README lists
its departures, and they match `LOCK.md`.

## 2. The primary number

Mean of 12 runs that differ in which six places a busy person keeps and in the
regression folds. The last column is how much those choices alone move it.

| Under 5 km minus over 500 km | People | Estimate | Run to run |
|---|---:|---:|---:|
| Held-out (author: 0.080) | 1,173 | **0.081** (0.050 to 0.115) | 0.004 |
| Development (author: 0.003) | 414 | −0.000 (−0.040 to 0.045) | 0.005 |
| Both halves together | 1,658 | **0.057** (0.032 to 0.083) | 0.003 |

In a single run, shuffling people gave p = 0.003 held-out (the smallest
possible with 300 shuffles), and resampling 6° by 7.5° blocks in place of small
ones barely widened the interval. Strangers' calls in the same backgrounds gave
0.004 (−0.007 to 0.015) over both halves.

**The halves disagree more than chance allows.** Among 11,415 random ways of
cutting the same map 35/65, 0.6% gave a gap as large as 0.077. I found no error
behind it. The held-out 0.080 is therefore probably on the high side, and 0.057
is the better single figure. Pooling was decided after both halves were seen,
so it is exploratory.

## 3. Is it neighbours, or East against West?

| Check, both halves together | Estimate |
|---|---:|
| Under 5 km minus 25–200 km | **0.004** (−0.020 to 0.030) |
| … with a made-up local accent of 3% planted | 0.025 (0.000 to 0.050) |
| … with a made-up local accent of 5% planted | 0.039 (0.014 to 0.063) |
| Near minus far, each region's average removed | 0.020 (−0.000 to 0.041) |
| Near minus far, eastern crows only (1,108 people) | 0.023 (−0.007 to 0.051) |
| Near minus far, California and interior West only | 0.040 (0.014 to 0.073) |
| Near minus far, no Pacific Northwest | 0.041 (0.017 to 0.064) |
| Near minus far, without harmonic contrast | 0.039 (0.014 to 0.063) |

So the missing neighbour effect is a bounded null, not an underpowered one. An
accent shared within about 10 km and worth 5% of the variation would have
shown. One worth 3% is at the edge of what the test can see.

## 4. Leakage, copies and other species

| Check | Held-out | Both halves |
|---|---:|---:|
| As planned | 0.081 | 0.057 |
| Stricter people: one shared day, or look-alike names nearby (181 fewer people) | 0.081 | 0.057 |
| Pairs inside one archive only | 0.089 | 0.067 |
| No other corvid detected in the file | 0.084 | 0.062 |
| … and the cut-out call itself named American Crow | 0.077 | 0.050 |

My own search for copies compared loudness traces across 4,445 near pairs. 15
matched above 0.9, and 432 above 0.7, where chance matches are common. Leaving
out every pair above 0.7 moved the pooled estimate from 0.055 to 0.050. None
of this explains the result.

## 5. Is the pitch gap in the crows?

California and the interior West minus the East, in semitones, over both
halves, resampling wide map blocks.

| Check | Gap |
|---|---:|
| The experiment's pitch, raw | −1.28 (−1.64 to −0.94) |
| My reading of the lowest partial | −1.31 (−1.58 to −0.98) |
| … where the two readings agree | −1.49 (−1.78 to −1.14) |
| Archive A / archive B | −1.32 / −1.23 |
| mp3 / m4a / wav | −1.31 / −1.09 / −1.68 |
| Winter / spring / summer / autumn | −1.17 / −1.24 / −1.43 / −1.26 |
| Faint / middle / loud calls | −0.82 / −1.44 / −1.57 |
| Few / many sounds a second | −1.20 / −1.35 |
| Low / middle / high harmonic contrast | −0.48 / −1.23 / −2.09 |
| No other corvid detected | −1.23 (−1.57 to −0.89) |
| Placebo: strangers' calls in the same backgrounds | +0.06 to +0.24 |
| Placebo: people dealt at random | +0.08 (−0.08 to 0.23) |

**This part stands.** The gap appears in every slice and grows where the calls
are cleaner, as a real difference should and a measuring error should not. It
is a shift of the whole distribution, not a tail of odd birds. The Midwest, with
few Fish Crows, reads 656 Hz like the rest of the East, so Fish Crows filed
under the wrong name do not explain it.

Two second opinions of mine failed and are not evidence either way. A
cepstrum reading agreed with the experiment on 29% of recordings. A reading of
the gap between the two strongest upper partials agreed on 12%. Pictures
showed the experiment's pitch lying on the visible harmonics and mine missing
them. The reading of the lowest partial agreed within 1.5 semitones on 67%.

## 6. Raw examples

Pictures of 48 random calls, 24 western and 24 eastern: 47 look like crow caws
and one (56185) is a stack of evenly spaced tones from something else.

## 7. The begging warning

The call types already stored in the database show the same drift from March to
October: 17.7% of crow detections on the Pacific Northwest coast are typed
begging against 1–2% in the East, a gap of 0.156 (0.108 to 0.363). The winter
gap is 0.074 but its interval touches zero (−0.006 to 0.100) once whole map
blocks are resampled, because the coast is only a few blocks. Seven winter
recordings with an isolated call were typed mostly begging. In pictures most
are short caws in an even series. The advice to distrust begging scores there
is sound. The winter figure alone does not prove it, and nobody has listened.

## What I could not check

Nothing here separates learning from body size or subspecies, and the sample
cannot. I did not rebuild the BirdNET view. Its neighbour contrast
(0.018) is matched by strangers' calls in the same backgrounds (0.013), so it
adds no evidence for neighbours either.
