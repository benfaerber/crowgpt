# 0345 · Does how raspy a caw is change from place to place?

**Yes, in both archives separately, and it is not the pitch map over again.**
A map of raspiness drawn from one archive predicts the people only the other
archive has, in both directions. Strangers' calls mixed into the same
backgrounds give nothing. The half of the recordings with the loudest calls
gives the same map, a little stronger. With pitch, pitch change and length
removed it still passes.

The roughest crows are on the Pacific Northwest coast. Their caws are 2.6 dB
rougher than the East's, in each archive, which is more than the 2.2 dB by
which two people's recordings in one place typically differ. Nothing else in
these experiments separates two places by more than people differ inside one.

[Plan](PLAN.md), committed before the per-archive numbers ·
[Results](results.json) · [Map](map.json) ·
[Follow-ups](exploratory.json) · 2026-12-18

## What was measured

Harmonic contrast: how many decibels the harmonics of a caw stand above the
gaps between them, taken as the middle value over the call. A clean caw scores
high and a rough one low. The average is 12.0 dB. Season, hour, file format,
noise and signal level were removed as in 0326. 8,759 recordings by 3,061
people, from the Macaulay Library (archive A) and a second archive (B).

## The whole map

Skill is the share of the variation between people that the map accounts for.

| Test | Raspiness | Pitch, same test |
|---|---:|---:|
| Drawn from A, scored on B's own 1,054 people | 0.101 (0.046 to 0.171) | 0.071 (0.038 to 0.104) |
| Drawn from B, scored on A's own 1,911 people | 0.120 (0.044 to 0.214) | 0.032 (−0.034 to 0.081) |
| Both pooled, tiles left out | 0.104 (0.040 to 0.182) | |
| Close recordings only, A to B | 0.100 (0.026 to 0.174) | |
| Close recordings only, B to A | 0.155 (0.049 to 0.276) | |
| Close recordings only, tiles left out | 0.115 (0.040 to 0.202) | |
| Pitch and shape removed, A to B | 0.073 (0.019 to 0.141) | |
| Pitch and shape removed, B to A | 0.090 (0.024 to 0.173) | |
| Pitch and shape removed, tiles left out | 0.074 (0.021 to 0.137) | |

Raspiness clears the planned bar. Pitch itself does not: drawn from the
smaller archive, the pitch map's interval includes zero. That was seen while
checking the code and written into the plan before the first run on
harmonics.

**Borrowed calls.** Three sets, both directions: −0.023 to −0.001, none above
zero. On left-out tiles: −0.001, 0.001 and −0.001. In one set the map did
slightly worse than guessing the average in both directions (−0.014 and
−0.023, intervals below zero). So backgrounds do not make this map.

**Close recordings** are the 4,380 whose calls stand furthest above the noise
floor, half of each archive. If distance and echo made the map it should fade
there. It did not.

## Places

Decibels, the first place minus the second. Negative is rougher. The places
were chosen on pitch, in 0344.

| Place | Both archives | A | B | Close recordings | Pitch and shape removed |
|---|---:|---:|---:|---:|---:|
| **West against East** | **−1.14** (−1.32 to −0.96) | −1.14 (−1.36 to −0.90) | −1.24 (−1.51 to −0.95) | −1.40 (−1.68 to −1.11) | −0.87 (−1.03 to −0.69) |
| **Pacific Northwest coast against the West** | **−1.43** (−1.68 to −1.16) | −1.52 (−1.83 to −1.23) | −1.32 (−1.80 to −0.81) | −1.96 (−2.34 to −1.58) | −1.23 (−1.49 to −0.97) |
| **Pacific Northwest coast against the East** | **−2.57** (−2.80 to −2.34) | −2.66 (−2.92 to −2.39) | −2.56 (−3.02 to −2.08) | −3.36 (−3.68 to −3.03) | −2.10 (−2.33 to −1.86) |
| **Far Northeast against the rest of the East** | **−0.63** (−0.88 to −0.38) | −0.59 (−0.91 to −0.28) | −0.58 (−0.95 to −0.20) | −0.51 (−0.89 to −0.13) | −0.27 (−0.49 to −0.04) |
| Florida against the rest of the East | +0.41 (0.08 to 0.75) | +0.26 (−0.14 to 0.68) | +0.69 (0.14 to 1.25) | +0.11 (−0.34 to 0.56) | +0.57 (0.29 to 0.86) |
| Inland Southeast against the rest of the East | +0.33 (0.01 to 0.65) | +0.29 (−0.10 to 0.66) | +0.44 (−0.06 to 0.95) | +0.17 (−0.25 to 0.58) | −0.01 (−0.30 to 0.26) |
| Appalachian piece against the pieces it touches | +0.10 (−0.12 to 0.33) | +0.11 (−0.16 to 0.39) | +0.05 (−0.32 to 0.40) | +0.23 (−0.08 to 0.54) | 0.00 (−0.20 to 0.20) |

The four in bold hold: same sign in both archives with both intervals
excluding zero, nothing like it on borrowed calls, and still there on close
recordings. People are 652 in the West, 2,262 in the East, 315 on the coast
and 435 in the far Northeast.

- On the coast, borrowed calls lean the other way: +0.19, +0.43 and 0.00
  against the West, the middle one with an interval above zero. The coast's
  backgrounds do not roughen a call.
- The far Northeast is rougher and lower. With pitch removed its roughness
  shrinks to −0.27 and neither archive shows it separately, so it may be one
  difference seen twice.
- Florida, the inland Southeast and the Appalachian piece differ in pitch and
  not in raspiness. 0331's unsettled cut had given a patch from New York to
  the Carolinas "stronger harmonics". This piece does not show it.

## Is it pitch again?

No. Pitch, the two pitch changes and length together account for 19% of the
variation in harmonic contrast between recordings, and the map survives their
removal. Across people inside one hexagon the two measures correlate at 0.18
(0.13 to 0.23). The two maps correlate at 0.37.

It works the other way too. Pitch with harmonic contrast removed:

| Place, on pitch | As published | Harmonics removed |
|---|---:|---:|
| West against East | −1.16 (−1.35 to −0.97) | −0.95 (−1.14 to −0.76) |
| Florida | −0.65 (−0.88 to −0.43) | −0.73 (−0.95 to −0.52) |
| Far Northeast | −0.64 (−0.86 to −0.42) | −0.51 (−0.73 to −0.30) |
| Inland Southeast | +0.72 (0.49 to 0.95) | +0.65 (0.43 to 0.88) |

The coast is the clearest case that these are two things. Its pitch is the
East's (+0.19 semitones, −0.19 to 0.54) and its roughness is the furthest
from the East's of any place.

## Xeno-canto

Looser, and outside the bar: no conditions can be removed there. Fifty people
found only in Xeno-canto. Their harmonic contrast follows what the map drawn
from A and B predicts for their hexagon at a correlation of 0.57 (0.37 to
0.73). West minus East is −3.3 dB (−4.6 to −1.9), 12 people against 34. The
same check on pitch gives a correlation of 0.13 (−0.14 to 0.51).

## Controls

- **No geography.** Harmonic contrast dealt among people within each archive,
  200 maps: one passed from A to B, none from B to A, none both.
- **A planted map.** The western side made rougher by 0.70 of a
  person-to-person spread, the size of 0331's pooled two-piece cut: found in
  50 of 50 from A to B and 49 of 50 from B to A.
- **The code** reproduced 0344's pitch scores across archives, 0.0712 and
  0.0322, before it was run on harmonics.
- **A mistake caught.** The first run's control stage imported an older
  experiment's module of the same name and ran that experiment's controls
  instead. The module was renamed and everything run again. Every other
  number came out identical.

## Follow-ups on the coast (not planned)

Decided after seeing the coast's size.

**It is not young birds.** Begging young are rough-voiced, and 0326's
call-type head scores a quarter of Pacific Northwest recordings as begging.
But the coast is as rough in winter, when nothing is begging.

| Coast against the East | Both archives | People on the coast |
|---|---:|---:|
| November to February | −3.00 (−3.38 to −2.61) | 78 |
| May to August | −2.47 (−2.80 to −2.12) | 175 |

**It gets rougher going north, and it stops at the mountains.**

| Against the East | Both archives | People |
|---|---:|---:|
| California | −1.48 (−1.71 to −1.24) | 325 |
| Oregon, coast side | −1.71 (−2.12 to −1.29) | 71 |
| Washington, coast side | −2.80 (−3.13 to −2.44) | 100 |
| British Columbia, coast side | −2.55 (−3.00 to −2.07) | 88 |
| Alaska | −3.26 (−3.96 to −2.60) | 18, archive A only |
| Inland at the same latitudes | −0.73 (−1.09 to −0.37) | 129 |

The coast is 1.84 dB rougher (1.43 to 2.25) than inland Washington, Oregon,
British Columbia, Idaho, Montana and Alberta, in both archives.

**The coast's caws are also longer**: 16% longer than the East's (12 to 21%)
and 12% longer than the West's (7 to 16%), in both archives. The pitch falls
more through the second half of the call.

Until 2020 the crows of this coast, from Puget Sound north to Alaska, were a
separate species, the Northwestern Crow, said to differ in voice. It was
merged into American Crow after a genetic study found the two blending across
more than 900 km of western Washington and British Columbia. A voice that
grows rougher from Oregon to Alaska and stops inland is what that history
would leave. This experiment did not test that.

## Limits

- Harmonic contrast is one number. Echo and distance could still differ by
  region in ways that signal level does not capture, such as forest against
  open country. Two archives agreeing and the close recordings argue against
  it. Borrowed calls only control the background.
- Nobody has listened. A rougher voice and a rougher call used more often
  would measure the same, and they are not separated here.
- The places were chosen on pitch. No map was cut on raspiness alone, since
  0344 found that cuts of this map do not hold their borders.
- The coast follow-ups were chosen after seeing the result.
- The first of 0326's seven measures to be tested this way after pitch. The
  other five have not been.

## What changed

- **The Accents page gets a second measure.** Raspiness goes on the map as a
  second layer, with the West, the Pacific Northwest coast and the far
  Northeast as the places that hold.
- **The Pacific Northwest coast is no longer "pitch like the East".** It is
  the most distinct place found so far, on raspiness and length, and the page
  says so.
- **A begging score from the Pacific Northwest should be doubted.** The
  call-type head was trained elsewhere and probably hears this rough, long
  caw as begging. That needs ears, and is in `FUTURE.txt`.
- **0330's raspiness layer** was a picture with a warning. The West, the
  coast and the far Northeast on it are now tested.
- Nothing in the models.
