# 0345 · Does how raspy a caw is change from place to place?

**Yes, in both archives separately. What it amounts to is three regions:
the East, the West, and the Pacific Northwest coast, which is the roughest by
a wide margin.**

A map of raspiness drawn from one archive predicts the people only the other
archive has, in both directions. Strangers' calls mixed into the same
backgrounds give nothing. The half of the recordings with the loudest calls
gives the same map, a little stronger.

An audit and a follow-up then changed five things in the first write-up, and
one thing on the Accents page that was already live:

- **The coast is solid.** 2.6 dB rougher than the East in each archive. No
  attack on it, by the audit or after, moved it far.
- **West against East holds but is partly its lower pitch.** Between a fifth
  and two thirds of its 1.1 dB goes when pitch and call shape are accounted
  for.
- **The far Northeast is not a separate finding.** Its roughness cannot be
  told apart from its lower pitch.
- **The map is three averages.** Inside the East nothing repeats from one
  archive to the other.
- **"Rougher going north" was wrong.** It is a step near the Columbia River,
  with no trend beyond it.
- **The coast's pitch is not settled.** 0344 and the Accents page say the
  coast is 1.35 semitones above the West. That holds on the pitch meter and
  vanishes on a second estimate. See "The coast's pitch" below.

[Plan](PLAN.md), committed before the per-archive numbers ·
[Results](results.json) · [Map](map.json) ·
[Follow-ups](exploratory.json) · [Audit](AUDIT.md) ·
[After the audits](coasthumps.json) · 2026-12-18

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

**The skill is three averages** (audit). The East's, the West's and the
coast's averages from one archive score 0.078 and 0.121 on the other, against
the map's 0.101 and 0.120. Scored inside the East alone the map gives 0.017
(0.000 to 0.033) and −0.002 (−0.024 to 0.019). So the map says which of three
regions a place is in and little more, and its shades inside the East should
not be read hexagon by hexagon.

**Borrowed calls.** Three sets, both directions: −0.023 to −0.001, none above
zero. On left-out tiles: 0.000, 0.001 and −0.001. In one set the map did
slightly worse than guessing the average in both directions (−0.014 and
−0.023, intervals below zero). So backgrounds do not make this map.

**Close recordings** are the 4,380 whose calls stand furthest above the noise
floor, half of each archive. If distance made the map it should fade there.
It did not.

## Places

Decibels, the first place minus the second. Negative is rougher. The places
were chosen on pitch, in 0344. The West here never includes the coast.

| Place | Both archives | A | B | Close recordings | Pitch and shape removed |
|---|---:|---:|---:|---:|---:|
| **West against East** | **−1.14** (−1.32 to −0.96) | −1.14 (−1.36 to −0.90) | −1.24 (−1.51 to −0.95) | −1.40 (−1.68 to −1.11) | −0.87 (−1.03 to −0.69) |
| **Pacific Northwest coast against the West** | **−1.43** (−1.68 to −1.16) | −1.52 (−1.83 to −1.23) | −1.32 (−1.80 to −0.81) | −1.96 (−2.34 to −1.58) | −1.23 (−1.49 to −0.97) |
| **Pacific Northwest coast against the East** | **−2.57** (−2.80 to −2.34) | −2.66 (−2.92 to −2.39) | −2.56 (−3.02 to −2.08) | −3.36 (−3.68 to −3.03) | −2.10 (−2.33 to −1.86) |
| Far Northeast against the rest of the East | −0.63 (−0.88 to −0.38) | −0.59 (−0.91 to −0.28) | −0.58 (−0.95 to −0.20) | −0.51 (−0.89 to −0.13) | −0.27 (−0.49 to −0.04) |
| Florida against the rest of the East | +0.41 (0.08 to 0.75) | +0.26 (−0.14 to 0.68) | +0.69 (0.14 to 1.25) | +0.11 (−0.34 to 0.56) | +0.57 (0.29 to 0.86) |
| Inland Southeast against the rest of the East | +0.33 (0.01 to 0.65) | +0.29 (−0.10 to 0.66) | +0.44 (−0.06 to 0.95) | +0.17 (−0.25 to 0.58) | −0.01 (−0.30 to 0.26) |
| Appalachian piece against the pieces it touches | +0.10 (−0.12 to 0.33) | +0.11 (−0.16 to 0.39) | +0.05 (−0.32 to 0.40) | +0.23 (−0.08 to 0.54) | 0.00 (−0.20 to 0.20) |

People are 652 in the West, 2,262 in the East, 315 on the coast and 435 in
the far Northeast.

In units of how far people sit from their own hexagon's average (2.2 dB):
coast against East 1.14, coast against West 0.63, West against East 0.51, far
Northeast 0.28. Across all seven of 0326's measures and these four places,
nothing else exceeds 0.65.

**The three in bold hold**: same sign in both archives with both intervals
excluding zero, nothing like it on borrowed calls, and still there on close
recordings.

Borrowed calls, the same contrasts on strangers' calls in these backgrounds,
both archives pooled, three sets:

| Place | Set 1 | Set 2 | Set 3 |
|---|---:|---:|---:|
| West against East | +0.03 | +0.01 | +0.04 |
| Coast against the West | +0.19 | +0.43 (0.15 to 0.71) | 0.00 |
| Coast against the East | +0.22 | +0.43 (0.20 to 0.68) | +0.04 |
| Far Northeast | +0.02 | −0.19 (−0.39 to 0.03) | −0.04 |

- **The coast's backgrounds do not roughen a call.** The one set that leans
  leans the other way, and the audit found that lean is which strangers were
  dealt: read directly, a coast background costs a stranger's call the same
  as an eastern one (−0.03, −0.13 to 0.08).
- **The far Northeast fell out.** The first write-up had it in bold. One
  borrowed set gives −0.35 in archive A alone (−0.61 to −0.08), over half of
  A's real −0.59. With pitch removed its roughness shrinks to −0.27, and
  under four of the audit's five ways of removing pitch neither archive
  excludes zero. It is lower-pitched and rougher, and here those are one
  difference seen twice.
- **Florida leans cleaner** and did not clear the bar: +0.41 pooled, with
  archive A's interval including zero. With pitch and shape removed it is
  cleaner in both archives (+0.47 and +0.78).
- **The inland Southeast and the Appalachian piece** differ in pitch and show
  nothing here. 0331's unsettled cut had given a patch from New York to the
  Carolinas "stronger harmonics". This piece does not show it.

## Is it pitch again?

**For the coast, no. For West against East, partly.**

Pitch, the two pitch changes and length together account for 19% of the
variation in harmonic contrast by a straight line, and the map survives their
removal. But a line under-removes (audit): a model allowed to bend explains
30%, and the meter itself is not neutral to pitch. On made-up voices of fixed
roughness a lower voice reads 0.15 to 0.66 dB rougher per semitone, because
more of its harmonics fit under the meter's ceiling.

| Pitch and shape removed by | A to B | B to A | West − East | Coast − East | Far Northeast |
|---|---:|---:|---:|---:|---:|
| One line (this experiment) | 0.073 | 0.090 | −0.87 | −2.10 | −0.27 |
| One line, learned inside hexagons | 0.080 | 0.100 | −0.93 | −2.18 | −0.33 |
| Steps, learned inside hexagons | 0.072 | 0.093 | −0.72 | −2.17 | −0.23 |
| Bent model, learned in the East only | 0.060 | 0.083 | −0.41 | −2.02 | −0.17 |
| Bent model, learned everywhere | 0.044 | 0.037 (−0.016 to 0.109) | −0.39 | −1.51 | −0.18 |

- The coast survives every row in both archives: −1.5 to −2.2.
- West against East falls to between −0.39 and −0.93. Both archives still
  exclude zero in every row. Among the lowest-pitched third of recordings,
  where over half the West's recordings are, the West is not rougher than the
  East (−0.25, −0.49 to 0.01). The coast is rougher at every pitch.
- The map still passes both directions in four of five rows, with thinner
  margins, and fails one direction in the harshest. That row can let call
  shape stand in for place, so it may remove too much.

Across people inside one hexagon the two measures correlate at 0.18 (0.13 to
0.23). The two maps correlate at 0.37.

Pitch with harmonic contrast removed:

| Place, on pitch | As published | Harmonics removed |
|---|---:|---:|
| West against East | −1.16 (−1.35 to −0.97) | −0.95 (−1.14 to −0.76) |
| Florida | −0.65 (−0.88 to −0.43) | −0.73 (−0.95 to −0.52) |
| Far Northeast | −0.64 (−0.86 to −0.42) | −0.51 (−0.73 to −0.30) |
| Inland Southeast | +0.72 (0.49 to 0.95) | +0.65 (0.43 to 0.88) |

## The coast's pitch (after the audits)

Two audit findings met here. This experiment's audit found the coast's pitch
in two humps: 36% and 41% of its calls are read at 740 Hz or over, against the
East's 15% and 20%, and more are read under 580 Hz too. 0346's audit found
that the meter reads harmonics under about 300 Hz apart at three times their
spacing. A low voice could be read as a high one.

[`coasthumps.py`](coasthumps.py) read all 8,759 recordings again call by
call. Each call's harmonic spacing was taken a second way that shares nothing
with the meter, from the ripple of its spectrum, and the comb was then set
near that spacing. The same calls were read: the reread contrast matches the
stored one to 0.0 dB.

**On the coast the two estimates agree on half the calls.**

| | Calls | Meter agrees with the spectrum | Meter reads three times it | Spectrum shows under 300 Hz |
|---|---:|---:|---:|---:|
| Pacific Northwest coast | 5,583 | 52% | 7.5% | 9.5% |
| West | 11,179 | 73% | 2.5% | 4.1% |
| East | 46,158 | 81% | 0.5% | 0.8% |

**Every other pitch result holds on every estimate. The coast's does not.**
Semitones, both archives pooled:

| Place, on pitch | Meter | Doubled and tripled calls mended | Only calls where both agree | The spectrum's spacing | Comb set near the spectrum's |
|---|---:|---:|---:|---:|---:|
| West against East | −1.30 | −1.53 | −1.48 | −1.87 | −1.61 |
| Florida | −0.68 | −0.59 | −0.72 | −0.77 | −0.62 |
| Far Northeast | −0.66 | −0.73 | −0.62 | −0.71 | −0.76 |
| Inland Southeast | +0.79 | +0.90 | +0.73 | +0.63 | +0.67 |
| Appalachian piece | +0.74 | +0.76 | +0.80 | +0.75 | +0.83 |
| **Coast against the West** | **+1.30** (0.92 to 1.68) | −0.06 (−0.65 to 0.49) | +0.98 (0.49 to 1.45) | −0.27 (−1.03 to 0.49) | +0.20 (−0.43 to 0.81) |
| Coast against the East | 0.00 | −1.59 | −0.49 | −2.14 | −1.41 |

These are as measured, with no conditions removed, which is why the first
column differs a little from 0344's. The five named places above the bold row
exclude zero on every estimate with both archives pooled. In one archive
alone, Florida's interval touches zero on two of the five and the inland
Southeast's on one.

So "1.35 semitones above the West, like the East" is what the meter says. A
second estimate puts the coast level with the West. Neither is shown to be
right. The meter and the spectrum disagree most on exactly these rough calls,
and nobody has listened. **The coast's pitch is not settled, and the Accents
page should stop presenting it as found.**

**The roughness does not depend on this.** Coast against the East, decibels:

| Calls used | Both | A | B |
|---|---:|---:|---:|
| All, as the meter reads | −2.69 | −2.85 | −2.56 |
| Only calls where the meter and the spectrum agree | −2.62 (−2.88 to −2.35) | −2.75 | −2.59 |
| Only those read under 740 Hz | −2.12 (−2.44 to −1.78) | −2.27 | −2.13 |
| The comb set near the spectrum's spacing | −2.42 (−2.71 to −2.13) | −2.46 | −2.53 |

Against the West the same four give −1.55, −1.47, −1.21 and −1.14, each
excluding zero in each archive.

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
  50 of 50 from A to B and 49 of 50 from B to A. That is the size of the gap
  already in this data. At half that size the audit finds it 21 and 15 times
  in 50, and both ways 3 times. So the test finds what was already known and
  little that is smaller.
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

The audit: every month of the year is between −2.0 and −3.3, and the smallest
are July and August, when young are about. The gap is larger in winter
because the East gets cleaner then, not because the coast changes.

**It is a step near the Columbia River, not a slope.** The first write-up
said "it gets rougher going north, and it stops at the mountains". The table
it rested on:

| Against the East | Both archives | People |
|---|---:|---:|
| California | −1.48 (−1.71 to −1.24) | 325 |
| Oregon, coast side | −1.71 (−2.12 to −1.29) | 71 |
| Washington, coast side | −2.80 (−3.13 to −2.44) | 100 |
| British Columbia, coast side | −2.55 (−3.00 to −2.07) | 88 |
| Alaska | −3.26 (−3.96 to −2.60) | 18 (16 in A, 2 in B) |
| Inland at the same latitudes | −0.73 (−1.09 to −0.37) | 129 |

The table leaves out 72 of the coast's 315 people, whose points fall on
shoreline and islands in no state outline. They are −3.01. What the audit
found with everyone in:

- Inside the coast there is no trend with latitude: −0.03 dB per degree
  (−0.08 to 0.03). From Washington north alone, +0.05.
- North of the Columbia against Oregon's side: −0.96 (−1.46 to −0.50).
  Archive A −1.10 (−1.64 to −0.59). Archive B −0.60 (−1.43 to 0.26), so B
  does not show the step alone.
- It peaks at 48 to 49°N (−3.53) and is back to −2.08 north of 52°N.
- Going inland north of 42°N: −2.6 west of 122°W, −1.19 and −1.30 from 121
  to 116°W, and −0.30 (−0.74 to 0.15) from 116 to 102°W. East of the Cascades
  it is as rough as the rest of the West, and like the East only east of
  116°W.

The coast is 1.84 dB rougher (1.43 to 2.25) than inland Washington, Oregon,
British Columbia, Idaho, Montana and Alberta, in both archives.

**The coast's caws are also longer**: 17% longer than the East's (12 to 21%)
and 12% longer than the West's (7 to 17%), in both archives. The audit found
they are flat-topped and not stretched by a tail: 54% longer at 3 dB below
the peak. The pitch falls less through the last third of the call (0.46
semitones against the East's 0.82), though on the coast every pitch figure
carries the doubt above.

Until 2020 the crows of this coast, from Puget Sound north to Alaska, were a
separate species, the Northwestern Crow, said to differ in voice. It was
merged into American Crow after a genetic study found the two blending across
more than 900 km of western Washington and British Columbia. A rougher voice
that starts near the Columbia and fades east of the Cascades is what that
history would leave. This experiment did not test that.

## What the audit checked

[AUDIT.md](AUDIT.md), by a separate agent with its own code. Every headline
number reproduced, and re-measuring every call from its clip returned the
stored value. On the coast it tried and failed to dent the result with:

- **Recording conditions.** Raw against conditions-removed, its own removal,
  file format (every archive A file is one format, so format explains nothing
  there), signal level, noise floor, year, mono and stereo, and matched
  recordings (−2.78).
- **Echo.** Coast calls die away faster after they end, not slower. The
  roughness is in the first and middle thirds of the call and fades in the
  last, and in the strong harmonics under 2 kHz. Echo builds through a call
  and fills the weak gaps first.
- **Who carries it.** Without the 20 most prolific coast recordists −2.54.
  Without the roughest quarter of coast people −1.90. Leaving out any one
  hexagon, −2.42 to −2.77. 90% of coast people sit below the East's median.
- **Call types.** The gap is in every slice: mostly plain calls −2.68, no
  begging detected −2.57, all alarm −2.34. Among calls BirdNET is surest are
  American Crows it is larger (−3.67 at 0.9 or more).

It listed fourteen points in the first write-up as wrong, overclaimed or left unsaid.
All are corrected here.

## Departures from the plan

- Results were to be given in decibels and in units of the spread inside a
  hexagon. The first write-up gave decibels only. The units are now under
  the places table.
- Pitch's own scores were to sit beside every harmonic one. They sit beside
  two of nine rows.
- Borrowed-call results by place were shown for the coast only. All four are
  now tabled.
- Nothing planned was dropped. The follow-ups are labelled as unplanned.

## Limits

- Nobody has listened. A rougher voice and a rougher call used more often
  would measure the same, and they are not separated here.
- Echo was probed, not measured. Two archives agreeing does not argue against
  it, since both record in the same habitats. The tails, the early part of
  the call and the lower harmonics do.
- 2.2 dB is how far people sit from their own hexagon's average. Two people
  in one hexagon differ by 2.4 dB on average, and 1,950 of the 3,061 people
  have one recording, so that spread is as much between recordings as between
  people.
- The places were chosen on pitch. No map was cut on raspiness alone, since
  0344 found that cuts of this map do not hold their borders.
- The coast follow-ups were chosen after seeing the result.
- Simultaneous callers cannot be seen, and other species were checked only
  through BirdNET's crow score.
- The first of 0326's seven measures to be tested this way after pitch. The
  other five have not been.

## What changed

- **The Accents page gets a second measure.** Raspiness goes on the map as a
  second layer, read as three regions. The Pacific Northwest coast and the
  West are the places that hold. The far Northeast is mentioned and not
  claimed.
- **The page stops saying the coast is higher-pitched than the West.** That
  claim was live, came from 0344, and does not survive a second estimate of
  pitch. The coast's card is now about its roughness, and says its pitch is
  not settled. 0344's write-up carries a pointer here.
- **The pitch meter needs fixing before it is used on a low or rough voice.**
  It disagrees with a second estimate on half the coast's calls. In
  `FUTURE.txt`.
- **A begging score from the Pacific Northwest should be doubted.** The
  call-type head was trained elsewhere and probably hears this rough, long
  caw as begging. That needs ears, and is in `FUTURE.txt`.
- **0330's raspiness layer** was a picture with a warning. The West and the
  coast on it are now tested.
- Nothing in the models.
