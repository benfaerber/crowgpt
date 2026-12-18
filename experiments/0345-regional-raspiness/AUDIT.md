# Audit of 0345 · regional raspiness

2026-12-18. Independent recomputation and attacks. Scripts and their JSON are in
[`audit/`](audit/), every script named `audit0345_*.py`. Nothing outside
`audit/` and this file was changed. None of the experiment's own modules were
imported. The older shared modules were: 0331's `Recordings`, 0326's call
finder, comb and stored measures, 0330's grid.

Decibels throughout, first place minus second, negative is rougher. "Coast" is
the experiment's Pacific Northwest region (west of 121°W, north of 42°N).
"West" is California and the interior West without the coast. A is the
Macaulay Library, B the second archive.

## Verdict

**The main conclusion survives.** Raspiness differs by place in both archives,
and nothing I could measure about the recordings fakes it. The rough coast is
the strongest result in the experiment and I could not dent it.

**Five things do not survive as written:**

1. *"The pitch falls more through the second half of the call"* has the sign
   backwards. The coast's pitch falls less.
2. *"It gets rougher going north"* is a step near the Columbia River, not a
   slope. Inside the coast there is no trend with latitude.
3. *"It stops at the mountains"* is too strong. East of the Cascades it is
   still as rough as the rest of the West, and it reaches the East's level only
   east of 116°W.
4. *"Not the pitch map over again"* holds for the coast by every removal. For
   West against East it is partly the pitch map: a fifth to two thirds of
   that gap goes when pitch and call shape are removed, the larger share when
   the removal is allowed to bend. The far Northeast is not separate from
   pitch at all.
5. *"2.2 dB by which two people's recordings in one place typically differ"*
   names the wrong quantity.

Two more that the page should know: the across-archive map skill is three
plain averages (East, West, coast) and almost nothing else, and the coast's
pitch is two humps whose average happens to be the East's.

## A. Recomputed

Own code from `Recordings()` and the archive tags
(`audit0345_recompute.py`, `audit0345_leftout.py`, `audit0345_borrowed.py`,
`audit0345_outside.py`). Estimates match to the last printed digit. Intervals
differ by up to 0.008 because my resampling seeds differ: given the
experiment's seed my code returns its interval exactly (0.0461 to 0.1708 for
A to B).

| | README | Audit |
|---|---:|---:|
| Pitch check, A to B | 0.0712 (0.038 to 0.104) | 0.0712 (0.038 to 0.105) |
| Pitch check, B to A | 0.0322 (−0.034 to 0.081) | 0.0322 (−0.035 to 0.080) |
| Raspiness, A to B, 1,054 people | 0.101 (0.046 to 0.171) | 0.1006 (0.045 to 0.164) |
| Raspiness, B to A, 1,911 people | 0.120 (0.044 to 0.214) | 0.1197 (0.040 to 0.213) |
| Close recordings, A to B | 0.100 (0.026 to 0.174) | 0.0997 (0.026 to 0.175) |
| Close recordings, B to A | 0.155 (0.049 to 0.276) | 0.1546 (0.051 to 0.281) |
| Pitch and shape removed by a line, A to B | 0.073 (0.019 to 0.141) | 0.0731 (0.017 to 0.134) |
| Pitch and shape removed by a line, B to A | 0.090 (0.024 to 0.173) | 0.0901 (0.021 to 0.173) |
| Borrowed calls, six scores | −0.023 to −0.001 | −0.0227 to −0.0005 |
| Left-out tiles, pooled (my own folds, reach fixed at 300 km) | 0.104 (0.040 to 0.182) | 0.118 (0.050 to 0.204) |
| Left-out tiles, close recordings | 0.115 (0.040 to 0.202) | 0.139 (0.049 to 0.250) |
| Xeno-canto, correlation with the map | 0.57 (0.37 to 0.73) | 0.573 (0.36 to 0.735) |
| Xeno-canto, West minus East | −3.3 (−4.6 to −1.9) | −3.30 (−4.56 to −1.92) |

| Place | Both | A | B |
|---|---:|---:|---:|
| West against East | −1.14 (−1.32 to −0.96) | −1.14 (−1.36 to −0.90) | −1.24 (−1.51 to −0.96) |
| Coast against West | −1.43 (−1.69 to −1.16) | −1.52 (−1.83 to −1.22) | −1.32 (−1.81 to −0.80) |
| Coast against East | −2.57 (−2.79 to −2.33) | −2.66 (−2.92 to −2.39) | −2.56 (−3.00 to −2.07) |
| Far Northeast against the rest of the East | −0.63 (−0.88 to −0.38) | −0.59 (−0.91 to −0.26) | −0.58 (−0.96 to −0.20) |

All identical to the README's. People counts, the 12.0 dB average and the
2.247 dB spread also match. I also measured every call again from its clip
with 0326's comb: the stored measure came back to 7e−15 dB on all 8,759
recordings.

The intervals above draw people again. Drawing whole tiles again
(`audit0345_clusters.py`) widens them, some to double, and all four places
still hold in each archive. The narrowest is the far Northeast: A −0.59
(−0.83 to −0.09), B −0.58 (−1.07 to −0.07).

## B. Attacks on the measure

### Does removing conditions create it or hide it? No.

As measured, before anything is removed: West −1.14, coast against West
−1.55, coast against East −2.69 (A −2.85, B −2.56), far Northeast −0.70.
Across archives as measured: 0.095 (0.043 to 0.157) and 0.116 (0.046 to
0.206). My own removal, a boosted model blind to place with bit rate, sample
rate, channels and year added: coast against East −2.63. The same model taught
on the East alone: −2.82. So removal changes nothing that matters.

### Signal level, noise floor, file format (`audit0345_conditions.py`)

- **Format cannot be it in A.** Every one of A's 6,442 files is the same thing:
  mp3, 256 kbps, 48 kHz, stereo. What people uploaded is not visible.
- B on the coast is 69% m4a, 22% wav, 9% mp3 against the East's 56%, 30%, 15%.
  Coast against East inside one format: m4a −2.54 (−3.07 to −2.00, 58 coast
  people), wav −2.50 (−3.73 to −1.29, 16), A's mp3 −2.66. West against East:
  m4a −1.28, wav −1.05.
- Signal above noise does not differ: coast minus East +0.5 dB (−0.3 to 1.3).
  The coast's noise floor is 2.3 dB higher in A (0.8 to 3.6) and not in B.
- Inside thirds of signal above noise, coast against East: −1.56, −2.81,
  −3.53 from quietest to loudest, each archive alike. It grows as the calls
  get louder, which is the opposite of what noise would do. Inside thirds of
  noise floor: −2.39, −2.97, −2.50.
- Each coast recording against East recordings of the same archive and format
  within 1.5 dB of its level and 3 dB of its floor (689 of 704 matched):
  −2.78 (−3.03 to −2.54), A −2.79, B −2.85.
- Year (before 2015, 2015 to 2020, 2021 on) and mono against stereo: coast
  against East is −2.4 to −3.9 in every slice with five or more coast people.

### Backgrounds, read directly (`audit0345_borrowed.py`)

0326 kept each stranger's call as it was before mixing. A recording's
background costs a stranger's call 0.98 dB on average. That cost does not
differ by place: coast against East −0.03 (−0.13 to 0.08), West against East
+0.04 (−0.04 to 0.12), far Northeast −0.07 (−0.18 to 0.02). This is a cleaner
reading than the README's, where the coast's +0.43 in one set is the luck of
which strangers were dealt and not a property of the coast's backgrounds.

### Echo and distance (`audit0345_remeasure.py`, `audit0345_echo.py`)

Borrowed calls cannot see echo, so I looked for it.

- **Tails.** How far the level has dropped 60 ms after a call ends: the
  coast's calls drop 1.8 dB *further* than the East's (A 1.2 to 2.4, B 0.4 to
  2.1). Among the 2,411 recordings standing 30 dB above the floor: 3.0 dB
  further. Echo would make tails slower. In the East a slower tail goes with
  lower contrast (correlation 0.37), as echo or a high floor would give, and
  the coast is on the other side of that.
- Inside thirds of tail speed, coast against East: −1.96, −2.66, −4.01. With
  level, floor and three tail measures removed by a model blind to place:
  −2.89 (A −2.98, B −2.89).
- **Where in the call.** First third −3.23, middle −3.67, last third −1.04.
  Echo builds through a call. This fades.
- **Which harmonics.** Teeth under 2 kHz −4.68, teeth above −1.13. Noise and
  distance fill the weak upper gaps first. This is in the strong lower ones.
  (The upper teeth have less room to differ in anyone, so this one is soft.)
- **A measure with no comb.** Periodicity from the autocorrelation at the
  tracked pitch: coast against East −4.16 dB (A −4.23, B −4.02), West against
  East −1.92.
- **Length is not a tail.** The coast's calls are 20% longer than the East's
  at 10 dB below the peak and 54% longer at 3 dB below it (47 to 62%; A 50%,
  B 65%). They are flat-topped, not stretched by an echo.

Echo was probed, not measured. Nothing here rules out a habitat effect that
leaves tails alone.

### A few people, one hexagon, one city? No. (`audit0345_carriers.py`)

- The coast's ten most-recorded people made 202 of its 704 recordings. Each
  person counts once, so it does not matter: without the top 20, −2.54.
- Without the roughest 10% of coast people −2.27. Without the roughest quarter
  −1.90. Medians: −2.64. 90% of coast people are below the East's median and
  78% below its lower quartile, in each archive.
- Each of 40 hexagons left out in turn: −2.42 to −2.77. Each of 109
  half-degree squares: −2.49 to −2.62.
- All 12 coast hexagons with five or more people are rougher than the East,
  and all 10 squares with eight or more.

### The 96 people in both archives

Without them: West −1.13 (A) and −1.16 (B), coast against West −1.50 and
−1.20, coast against East −2.62 and −2.35, far Northeast −0.62 and −0.66, all
intervals excluding zero. The map drawn without them: 0.101 (0.045 to 0.164)
and 0.108 (0.027 to 0.203).

### Call types and whether they are crows (`audit0345_types.py`)

- The coast's mix is different. Share of typed detections that are begging:
  coast 16%, West 5%, East 1%. Alarm: 39%, 50%, 61%. Mostly plain calls: 32%,
  30%, 27%.
- The gap is in every type. Coast against East among recordings that are
  mostly plain calls −2.68 (A −2.77, B −2.49); every detection a plain call
  −2.65; every detection an alarm call −2.34; no begging detected −2.57 (A
  −2.62, B −2.72). West against East among mostly plain calls −1.42.
- BirdNET is less sure the coast's single calls are American Crows: median
  score 0.62 against 0.81, and lower by 0.16 in each archive. Among
  recordings whose single calls score 0.5 or more the gap is −2.96, and 0.9
  or more −3.67 (48 coast people, 45 of them in A). BirdNET has no
  Northwestern Crow class to lose them to. So these are not other birds, and
  BirdNET hears the difference too.

### Busy recordings (`audit0345_crowd.py`)

Overlapping callers would fill the gaps. Events a minute and the share of
quiet do not differ between coast and East. Slightly more of the coast's
events stand alone (+0.06, 0.03 to 0.09), which leans the other way. The gap
holds in every third of each (−2.05 to −3.24). Two birds calling at the same
instant cannot be seen this way.

### Does the comb move with pitch or length on its own? (`audit0345_meter.py`)

Made-up voices through 0326's comb, roughness held fixed.

- **Length: no.** 0.12 s to 0.45 s moves the reading by 0.1 dB under hiss and
  0.7 dB under wobble.
- **Glide: little.** Six semitones across the call costs 1 dB.
- **Pitch: yes, by 0.15 to 0.66 dB a semitone at realistic contrast.** Under
  added hiss the reading is nearly flat (−0.03 to 0.15, the last at 12 dB of
  contrast). Under cycle-to-cycle wobble a lower voice reads rougher, 0.35 to 0.66 dB a
  semitone, because more harmonics fit under 3.8 kHz and the upper ones smear
  first.
- The experiment's line took out 0.11 dB a semitone in A and 0.25 in B. The
  West is 1.2 to 1.3 semitones lower, so the comb alone could make 0.2 to
  0.85 dB of its 1.14, and the line took out 0.1 to 0.3. The coast's average
  pitch is the East's, so none of its 2.57.

### Is a line enough? (`audit0345_shape.py`)

No. The four measures explain 19% of harmonic contrast by a line and 30% by a
model that may bend.

| Pitch and shape removed by | A to B | B to A | West − East | Coast − East | Far Northeast |
|---|---:|---:|---:|---:|---:|
| One line (the experiment) | 0.073 (0.017 to 0.134) | 0.090 (0.021 to 0.173) | −0.87 | −2.10 | −0.27 |
| One line, learned inside hexagons | 0.080 (0.022 to 0.143) | 0.100 (0.028 to 0.186) | −0.93 | −2.18 | −0.33 |
| Steps over tenths, learned inside hexagons | 0.072 (0.012 to 0.139) | 0.093 (0.014 to 0.191) | −0.72 | −2.17 | −0.23 |
| Bent model, learned in the East only | 0.060 (0.006 to 0.120) | 0.083 (0.003 to 0.187) | −0.41 | −2.02 | −0.17 |
| Bent model, learned everywhere | 0.044 (0.007 to 0.089) | 0.037 (−0.016 to 0.109) | −0.39 | −1.51 | −0.18 |

- The last row can let call shape stand in for place, so it may remove too
  much. The two "inside hexagons" rows cannot, and they are the fair ones.
- **"A second thing" survives** in four of five, both directions, with thinner
  margins than the README shows. It fails one direction in the harshest.
- **The coast survives everything**: −1.5 to −2.2, both archives' intervals
  excluding zero in every row.
- **West against East shrinks to −0.39 to −0.93.** Both archives still exclude
  zero in every row, so it holds, but up to two thirds of it can be what its
  lower pitch and its call shape predict.
- **The far Northeast does not stand apart from pitch.** In four rows neither
  archive excludes zero. In the fifth only A does.
- Among the lowest-pitched third of recordings, where 54% of the West's
  recordings are, the West is not rougher than the East: −0.25 (−0.49 to
  +0.01). Middle third −0.77, highest −2.54. The coast is rougher at every pitch: −1.34,
  −2.35, −4.05. In the East contrast climbs with pitch (11.1 to 13.7 dB from
  the lowest fifth to the highest). In the West and on the coast it does not.

### The coast's pitch is two humps (`audit0345_halfsteps.py`)

Not asked for, found on the way. Share of calls tracked at 740 Hz or over, A
and B: coast 36% and 41%, East 15% and 20%, West 10% and 13%. Under 580 Hz:
coast 30% and 36%, East 22% and 16%, West 43% and 37%. Coast against East
across people, share at 740 Hz or over: +0.20 (0.16 to 0.24), A +0.19, B
+0.23. Under 580 Hz: +0.12 (0.08 to 0.15), both archives. The upper hump is
there in winter (34% of coast recordings against the East's 22%). Its
recordings are the coast's roughest (9.1 dB against 9.9 for the rest) and
are long (245 ms against 157 ms for the East's high ones, which are the
East's cleanest). So "its pitch is the East's" is true of the average only.

I looked for a second set of peaks halfway between the harmonics, which would
mean the comb is an octave high. None anywhere. A self-check shows that test
is weak: with strong in-between peaks the comb simply reports the lower
pitch. Whether the upper hump is a true pitch needs ears.

### The winter check (`audit0345_types.py`)

Sound. The database's dates equal the archives' own observation dates for all
8,759 recordings (checked once by hand, not in a script), and my months
reproduce the README's row exactly.

- November to February: −3.00 (−3.38 to −2.61), 148 coast recordings by 78
  people, 69 in A and 11 in B. B alone is −3.17 (−4.36 to −2.16).
- December and January only: −2.95 (47 people). Winter with no begging
  detected: −2.93 (70). Winter, mostly plain calls: −3.29 (34, of whom 30 in
  A).
- Every month of the year is between −2.0 and −3.3. The smallest are July and
  August, when young are about. That is the wrong way round for begging.
- The gap is larger in winter because the East gets cleaner then (+0.53,
  0.29 to 0.79, as measured). The coast does not change (0.00).

### North, and inland (`audit0345_coastline.py`)

- **No slope inside the coast.** Decibels per degree of latitude across coast
  people: −0.03 (−0.08 to +0.03); A −0.03, B −0.02, neither excluding zero.
  Washington, British Columbia and Alaska alone: +0.05 (−0.02 to 0.12). The
  slope appears only when California is added (−0.08, −0.10 to −0.06).
- By latitude against the East: 32 to 36°N −1.22; 36 to 39 −1.68; 44 to 46.2
  −1.69; 46.2 to 48 −2.63; 48 to 49 −3.53; 49 to 52 −2.87; north of 52 −2.08.
  It peaks around the Salish Sea and comes back. (39 to 42 and 42 to 44 have
  18 and 10 people: −1.75 and −3.04.)
- **It is a step.** North of the Columbia against the Oregon side: −0.96
  (−1.46 to −0.50); A −1.10 (−1.64 to −0.59); B −0.60 (−1.43 to +0.26), so B
  does not show it alone. Oregon's side against California: −0.36 (−0.81 to
  +0.10).
- The README's table by state leaves out 72 of the coast's 315 people (155
  recordings) whose point falls in no state outline: shoreline and islands.
  They are −3.01, and 58 of the recordings are north of 55°N. "Alaska, 18,
  archive A only" is 16 from A and 2 from B.
  North of 50°N the region also takes in interior British Columbia, since
  121°W is far inland there.
- **Inland.** North of 42°N against the East by longitude: west of 122°W
  −2.6; 122 to 121 −1.90 (18 people); 121 to 119 −1.19 (24); 119 to 116 −1.30
  (41); 116 to 102 −0.30 (−0.74 to +0.15, 93). The −0.73 "inland" figure
  averages two different things. The coast against inland, −1.84 in both
  archives, reproduces.

### The yardstick (`audit0345_recompute.py`)

2.247 dB is the standard deviation of person-by-hexagon averages around
their hexagon's average. It is not how much two people differ. Two people of
one hexagon differ by 1.9 dB at the median, 2.4 dB on average and 3.2 dB
root-mean-square (67,654 pairs). The coast's 2.57 is above the first two and
below the third. 1,950 of the 3,061 people have one recording, so the spread
is as much recording-to-recording as person-to-person. Across all seven
measures and the four places, nothing else exceeds 0.65 of its own spread, so
"nothing else separates two places by more" stands.

## C. README against the results

Every number in the README was checked against `results.json` and
`exploratory.json`. All match except the small ones listed last.

**Wrong**

1. *"The pitch falls more through the second half of the call."*
   `pitch_fall` is the last third minus the middle third, and the coast minus
   the East is +0.38. As measured the East drops 0.82 semitones there and the
   coast 0.46. → "The pitch falls less through the last third of the call
   (0.46 semitones against the East's 0.82)."
2. *"the 2.2 dB by which two people's recordings in one place typically
   differ."* → "about 1.1 times the 2.2 dB spread of people around their own
   hexagon's average. Two people in one hexagon differ by 2.4 dB on average."

**Claims more than the numbers support**

3. *"It gets rougher going north, and it stops at the mountains"* and *"A
   voice that grows rougher from Oregon to Alaska and stops inland."* → "It is
   about 1 dB rougher from Washington north than in Oregon and California,
   with no trend beyond that. East of the Cascades it is as rough as the rest
   of the West, and like the East only east of 116°W." Say that B does not
   show the Oregon step alone, and that the state table omits 72 people.
4. *"Is it pitch again? No."* and the opening *"it is not the pitch map over
   again."* → true for the coast. Add that a line under-removes (19% against
   30%), that West against East falls to between −0.39 and −0.93, and that
   among low-pitched recordings the West is no rougher than the East.
5. *"Its pitch is the East's."* → "Its average pitch is the East's, from two
   humps: more calls under 580 Hz and more at 740 Hz or over, in both
   archives."
6. *"Florida, the inland Southeast and the Appalachian piece differ in pitch
   and not in raspiness."* Florida is +0.41 (0.08 to 0.75) pooled, and with
   pitch and shape removed both archives exclude zero (+0.47 and +0.78). →
   "did not clear the bar on raspiness. Florida leans cleaner, and with pitch
   and shape removed it is cleaner in both archives."
7. *"nothing like it on borrowed calls"* for all four in bold. For the far
   Northeast one set gives −0.19 pooled (−0.39 to +0.03) and −0.35 in A
   (−0.61 to −0.08), over half of A's −0.59. It cleared that bar by 0.03 dB.
8. *"A map of raspiness drawn from one archive predicts the people only the
   other archive has."* True, and it is three averages
   (`audit0345_content.py`). East, West and coast averages from one archive
   score 0.078 and 0.121 on the other, against the map's 0.101 and 0.120.
   Scored inside the East alone the map gives 0.017 (0.000 to 0.033) and
   −0.002 (−0.024 to 0.019). The page's layer should not be read hexagon by
   hexagon in the East.
9. Limits: *"Two archives agreeing and the close recordings argue against
   it."* Both archives record in the same habitats, so their agreement argues
   against recordists and file handling, not against echo. The tails, the
   first third of the call and the lower harmonics are better evidence.
10. *"On the coast, borrowed calls lean the other way."* The conclusion is
    right. The lean is which strangers were dealt.
11. What changed: the far Northeast is listed as a place for the raspiness
    layer. By the README's own reading and the table above it is not separate
    from that place's lower pitch.

**Small figures**

- Borrowed calls on left-out tiles: −0.0001, 0.0008, −0.0013, so "0.000,
  0.001 and −0.001", not "−0.001, 0.001 and −0.001".
- Length: 2^0.221 is 16.6% and 2^0.222 is 16.6%, so "17% longer than the
  East's" and "(7 to 17%)" for the West.

**Planned and not done, without saying so**

- "Reported in decibels and in units of how much people differ inside one
  hexagon": the tables are in decibels only.
- "Pitch's own scores are printed beside every harmonic one": pitch is beside
  two of nine rows.
- Test 3 ran test 2 on borrowed calls for every place. The README reports the
  coast's only (see 7).

Nothing planned was dropped. The follow-ups are labelled as unplanned.

## D. Controls (`audit0345_dealt.py`)

- `dealtmaps.py` does what the README says: people are dealt inside each
  archive's own set, among people with as many hexagons, and the planted step
  lowers everything outside the East by 0.70 × 2.247 = 1.57 dB.
- **1 of 200 is plausible.** My own dealt maps: 0 of 200 in each direction.
  The test is stricter than 2.5% because a map of nothing scores below zero
  on new people (average −0.005 and −0.016). The largest dealt skill was
  0.006 and 0.001, against the real 0.101 and 0.120.
- **The planted size is the size already seen.** 0.70 spreads is 0331's
  smoothed two-piece gap, and it is also this experiment's own gap between
  everything outside the East and the East (−1.59 dB, 0.71 spreads). At that
  size I find it in 50 of 50 both ways. At half (0.79 dB): 21 and 15 of 50, 3
  both ways. At a quarter: 2 and 3. So the control shows the test would find
  what was already known to be there, and little that is smaller. The README
  should say so.
- `results.json`'s control block carries this module's keys, so the renamed
  module is the one that ran. The history of the mistake cannot be checked.

## Not checked

- Nobody listened, and neither did I. A rougher voice and a rougher call used
  more often are still not separated, and the upper pitch hump is unexplained.
- What people uploaded to A before it was re-encoded.
- Echo directly. Overlapping callers directly.
- How people are joined across archives (0326's catalogue), and the stored
  conditions-removed measures, which I took from 0331's cache. The measure
  itself I rebuilt from the clips.
- Florida, the inland Southeast and the Appalachian piece: read against
  `results.json`, not recomputed.
- The sentence about the Northwestern Crow against any outside source.

## Running it

`AUDIT0345_CACHE` sets where the three caches go (file facts, the
re-measurement, the row table). I kept them outside the repository and
outside `data/`. Unset, they go to
`data/experiments/0345-regional-raspiness/audit/`. Every script runs in under
a minute on CPU. `audit0345_remeasure.py` and `audit0345_files.py` build
caches the others read.
