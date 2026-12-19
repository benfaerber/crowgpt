# Audit of 0623

**Verdict: stands, with four readings changed.** Place in BirdNET's
fingerprint has more than one dial, and the interior West is off the line
from the East to California. With my own folds, dials, reader and scoring I
got 40.3% through one dial and 50.9% through five; the best single direction
for the guess gets 41.1%; and the interior West is 0.34 of the
California-to-East distance off the line by an estimator that shares nothing
with the author's. Neither gave way to other folds, map blocks held out, each
archive, each season, each part of the interior, or a blend I planted myself,
though the distance off the line needs 16 directions of the fingerprint or
more to show. The control 0623 did not run comes out for the calls: sounds
that are no crow, cut from the same recordings, guess the region 19% of the
time through one dial and through five, where the crow calls beside them go
from 37% to 46%.

What changed:

- **The Northwest coast is two things.** Oregon west of 121°W is 0.36 off
  the line, about where the interior West is. Washington is 1.13 off and
  British Columbia with Alaska 1.01. The six-way model calls Oregon's coast
  recordings California 37% of the time and Northwest coast 34%. The README's
  0.86 is an average of the two.
- **"A blend in each bird, or a mix of birds" reads the chances the wrong
  way.** A chance is a squashed score, so chances pile up at the ends whatever
  the birds do. On the dial itself 54% of the interior's recordings fall
  between the two ends. A mix of California's and the East's recordings would
  put 23% there.
- **The second dial is weaker when the place is held out.** Among California,
  the interior West and the East it adds 4.4 points with recordists held out,
  4.5 with 2° map blocks, 3.6 with states and 2.9 with 5° blocks. The plan's
  bar was 3.
- **The Northwest coast layer runs inland further than the sound does.** The
  layers are not the model recognising a recording's neighbours: 81 to 88% of
  each layer's lift is still there when the model never heard anyone within a
  5° block or 100 km of it. But the 300 km smoothing paints 49 to 52%
  Northwest coast on hexagons east of the Cascades whose own recordists
  average 9 to 20%.

Smaller: "the third adds the most" is the order the dials come in and not a
fact about place (section 3); the quiet gaps' own distance off the line is
not the calls' (section 10); "77%" for the interior matches nothing I can
compute (section 13).

The code is in `audit/`. It reads the earlier audit's cache of what `Heard`
loads and shares no folds, dials, models, distance estimators or scoring with
`dials.py`, `guessing.py` or `regionset.py`. I wrote the six regions again
from the description of their lines and all 8,759 labels agree. Each script
writes a JSON beside it (`audit0623_line.py` writes `line.json`) and reports
through `crowgpt.progress.Run`; the longest takes two minutes at eight
threads. `audit0623_others.py` and `audit0623_species.py` need the earlier
audit's caches (`AUDIT0349_SCRATCH`) and run BirdNET's last layer on the CPU.

Every percentage is balanced accuracy with each recordist weighing the same,
from models that never saw the recordist, unless it says otherwise. "Told
from" is ranked: the chance a recordist of the region scores higher on it
than one from elsewhere. Distances off the line are shares of the
California-to-East distance; the squared figure is the one with an interval.

## 1. Order of events

`PLAN.md` was committed at 14:04 (3d5070be), the code and its self-test at
14:08 (4f534f88, "nothing run on real ones yet"), the results at 14:11
(02cb9da0). `Verdict` in `run.py` applies the bars as the plan states them.
`regionmaps.py`, the leanings table and the Northwest coast's place are
marked "not planned" where they appear. `dialscheck.py` passes its nine
checks. A later commit (b50718c4, 14:19) moved the six chances into
`regionchances.py` for the page's builder and changed no figure.

## 2. The figures again

Running the author's `Contest`, `Distances` and `Between` on the cached rows
with my labels gives `results.json` to the digit, for the calls and the quiet
gaps. The chances the page's builder reads (`chances.pkl`) are that code's
output exactly.

| Figure | Author | Mine |
|---|---:|---:|
| Six regions, one dial | 40.6% (39.0–42.2) | **40.3%** (38.7–42.0) |
| Two | 44.0% | 44.3% |
| Three | 49.2% | 48.3% |
| Five | 51.7% (50.0–53.3) | **50.9%** (49.3–52.6) |
| Every direction | 52.4% | 51.9% |
| Five over one | 11.1 (9.3–12.9) | 10.6 (8.8–12.4) |
| Two over one | 3.4 (2.0–4.8) | 3.9 (2.4–5.5) |
| Six ways of dealing recordists into folds, one and five | | 39.8 to 40.5, 50.5 to 51.9 |
| Labels dealt among recordists, one and five | 16.5%, 16.6% | 17.0%, 16.9% |
| California, interior, East: one dial, two | 66.8%, 71.3% | 66.6%, 71.0% |
| Two over one | 4.5 (2.6–6.5) | 4.4 (2.5–6.2) |
| Interior told from the other two, one dial and two | 0.74, 0.84 | 0.74, 0.84 |
| Interior West along the line | 0.41 (0.37–0.46) | 0.43 (0.39–0.47) |
| Off it, squared | 0.114 (0.092–0.137) | **0.115** (0.088–0.145) |
| Northwest coast along the line | 1.01 (0.95–1.10) | 1.08 (0.99–1.15) |
| Off it, squared | 0.74 (0.48–1.00) | 0.77 (0.60–0.95) |
| Share of the distance on the first three dials | 76%, 16%, 7% | 78%, 15%, 6% |

**Could not break it.** The scoring and the distance code do what they say.

## 3. One dial built other ways

If any one direction came near five dials, place would have one dial after
all. Fisher's first dial is the direction along which region averages differ
most, which need not be the best one for guessing.

| One dial, built as | Six regions |
|---|---:|
| Fisher's first dial, straight reader (the author's) | 40.3% |
| The same, read by boosted trees, so any shape of reading | 40.7% |
| The same, regions counted by their recordings | 40.1% |
| The one direction that is best for the six-way guess itself | **41.1%** |
| The same, any shape of reading | 40.6% |
| The dial the Accents page shows (West against East), straight reader | 37.0% |
| The same, any shape of reading | 36.3% |
| The best two directions for the guess | 47.5% |
| The best three | 50.6% |
| The best five | 51.9% |
| Fisher's five | 50.9% |

Five dials beat the best single direction by 9.8 points (7.9 to 11.5), and by
10.3 (8.4 to 12.2) when it may be read in any shape. "The best direction" is
a logistic regression whose weights are held to rank one, started from
Fisher's dial and from three random ones.

**Could not break it. One sentence changed.** The README says the third dial
adds the most (3.4, then 5.2). That is the order Fisher's dials come in, by
distance with each region counting once. Ordered by what helps the guess, the
second direction adds 6.4 points (4.8 to 7.9) and the third 3.1 (1.7 to 4.6).

Where the gain goes, share of each region's recordists called right:

| Dials | California | Interior West | Northwest coast | Midwest | South | Northeast |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 46% | 45% | 66% | 7% | 49% | 30% |
| 5 | 62% | 53% | 67% | 31% | 47% | 45% |

With one dial the Midwest is hardly ever named. About two fifths of the gain
is California and the interior West coming apart and the rest is inside the
East. With the East as one class, California, the interior West, the coast
and the East are guessed 60.0%, 63.3% and 67.1% through one, two and three
dials: the second adds 3.3 (1.4 to 5.1) and the third 3.8 (2.4 to 5.2). So
the West alone needs all three it can have.

## 4. How the dials are built and dealt

| Check | One dial | Five | Five over one |
|---|---:|---:|---:|
| 8 directions of the fingerprint | 35.0% | 38.3% | 3.3 (1.7–5.0) |
| 16 | 38.1% | 46.0% | 7.9 (6.2–9.8) |
| 32 | 40.6% | 48.8% | 8.2 (6.5–10.0) |
| 64, the plan's | 40.3% | 50.9% | 10.6 (8.8–12.4) |
| 128 | 40.7% | 52.3% | 11.6 (9.7–13.5) |
| 256 | 40.8% | 52.8% | 12.0 (10.2–13.8) |
| No ridge; ridge 0.1; ridge 1 | 40.3, 40.5, 39.9 | 50.9, 50.9, 50.9 | 10.6, 10.4, 11.0 |
| Regions counted by their recordings | 40.1% | 50.9% | 10.8 (9.0–12.8) |
| Every region cut to 254 recordists, three draws | 40.5% | 51.1% | 10.5 |
| Recordists joined on a shared spot or outing (2,741 groups from 3,061) | 39.7% | 51.2% | 11.5 (9.6–13.4) |
| Map blocks of 2° by 2.5° held out whole (244 blocks) | 39.2% | 50.1% | 10.9 (9.1–12.7) |
| Blocks of 5° by 5° (76 blocks) | 40.1% | 48.1% | 7.9 (6.0–9.8) |
| States and provinces held out whole (62, ten folds) | 37.9% | 45.9% | 8.0 (6.1–10.1) |
| Archive A alone (6,442 recordings) | 40.3% | 51.6% | 11.3 (9.1–13.5) |
| Archive B alone (2,317) | 39.6% | 47.7% | 8.1 (4.6–11.3) |
| Taught on A, scored on recordists only in B (1,961) | 40.2% | 49.9% | 9.7 (6.2–12.9) |
| Taught on B, scored on recordists only in A (5,966) | 39.2% | 49.5% | 10.3 (8.1–12.6) |
| Labels dealt among recordists, five deals | 17.0% | 16.9% | −0.1 |

**Could not break it.** The gain is not the ridge, the weighting, the big
regions or a leak across folds. It falls from 10.6 to about 8 when the place
is held out as well as the recordist, and it needs room: the eight strongest
directions of the fingerprint hold a third of it.

Fisher's second dial by itself is the weak step. Two over one is 3.9 with
recordists held out, 2.9 (1.6 to 4.4) with 5° blocks, 1.9 (0.2 to 3.5) with
states, and 1.3 (−1.7 to 4.0) in archive B alone.

## 5. On the line or off it: the estimator

The author multiplies differences between region averages from two halves of
the recordists, so noise does not count as distance. The space those
averages live in (64 directions, standardised, the spread inside regions made
round) is fitted on every row with its label. If that leaked, a region could
come out off the line for having been told apart.

| Estimator | Interior along | Off, squared | Coast along | Off, squared |
|---|---:|---:|---:|---:|
| The author's | 0.41 (0.37–0.46) | 0.114 (0.092–0.137) | 1.01 | 0.74 (0.48–1.00) |
| My own halves, my code | 0.41 (0.37–0.45) | 0.113 (0.093–0.133) | 1.01 | 0.74 (0.52–0.95) |
| Noise taken off by formula, no halves, a recordist one vote | 0.43 (0.39–0.47) | **0.115** (0.088–0.145) | 1.08 | 0.77 (0.60–0.95) |
| The same, a recording one vote | 0.41 (0.37–0.46) | 0.114 (0.092–0.140) | 1.01 | 0.73 (0.50–0.97) |
| Space fitted on half the recordists, distances from the other half, six fits | 0.43 | 0.114 (0.083 to 0.139 across the six) | 1.10 | 0.77 (0.63 to 0.95) |

A blend planted in the real recordings: the interior West left out, and 340
recordists taken from California and the East, 41 to 59, labelled the middle.
Twenty draws.

| Planted blend | Along | Off, squared | Intervals wholly above zero |
|---|---:|---:|---:|
| The author's estimator | 0.37 | −0.005 (−0.018 to 0.006 across draws) | 0 of 20 |
| Mine | 0.40 | −0.001 (−0.009 to 0.012) | 0 of 20 |

**Could not break it.** A true blend comes out on the line by both
estimators, and fitting the space on recordists the distances never use moves
nothing. The author's estimator leans slightly low: two of its twenty
intervals sit wholly below zero.

One thing about my own first try, since it is the kind of mistake that
passes: I bootstrapped the noise-corrected estimate plainly and every one of
the twenty planted blends came out "off the line". Recordists drawn again
scatter around the averages as they stand, noise included, so the draws
centre on the uncorrected figure. `Apart.read` moves them by that gap. The
author's halves do not have the problem.

## 6. Other spaces

| Space | Interior along | Off | Coast along | Off |
|---|---:|---:|---:|---:|
| 8 strongest directions, made round | 0.43 | 0.12 (squared 0.014, −0.001 to 0.034) | 1.46 | 0.55 |
| 16 | 0.50 | 0.27 (0.074, 0.050–0.107) | 1.24 | 0.77 |
| 32 | 0.46 | 0.31 | 1.15 | 0.88 |
| 64, the plan's | 0.43 | 0.34 | 1.08 | 0.88 |
| 128 | 0.41 | 0.36 | 1.06 | 0.88 |
| 256 | 0.41 | 0.38 | 1.03 | 0.90 |
| 64, standardised, not made round | 0.40 | 0.46 | 0.75 | 1.07 |
| 64, ridge 0.1 | 0.42 | 0.35 | 1.03 | 0.91 |
| All 1,024 numbers as stored, plain distance | 0.43 | 0.29 (0.085, 0.060–0.114) | 1.34 | 0.92 |

**Could not break it, and "a third" has a range.** The interior West is 0.27
to 0.46 off the line in every space with 16 directions or more, and in the
raw fingerprint with nothing fitted at all. In the eight strongest
directions it is on the line. So the first dial lives in the loud part of
the fingerprint and the interior's own part in the quieter part. The coast's
place along the line is not a fixed number: 0.75 to 1.46.

## 7. Slices of the recordings

The interior West, noise taken off by formula:

| Slice | Interior recordings | Along | Off, squared |
|---|---:|---:|---:|
| Interior and East at least 1° from any region line | 659 | 0.41 | 0.112 (0.089–0.141) |
| 2° | 627 | 0.40 | 0.110 (0.085–0.137) |
| 4°, which leaves 117° to 106°W | 345 | 0.40 | 0.105 (0.070–0.144) |
| Archive A alone | 550 | 0.43 | 0.104 (0.076–0.141) |
| Archive B alone | 141 | 0.43 | 0.151 (0.093–0.235) |
| Winter | 142 | 0.37 | 0.090 (0.051–0.129) |
| Spring | 193 | 0.43 | 0.148 (0.102–0.194) |
| Summer | 217 | 0.48 | 0.099 (0.037–0.171) |
| Autumn | 139 | 0.40 | 0.110 (0.068–0.150) |
| Three calls averaged | 582 | 0.42 | 0.126 (0.097–0.159) |
| One or two calls | 109 | 0.43 | 0.074 (0.018–0.148) |
| BirdNET sure of an American Crow (0.9) and no other species above 0.1 | 138 | 0.41 | 0.130 (0.084–0.189) |
| No other species above 0.02, ravens and Fish Crow included | 176 | 0.45 | 0.110 (0.073–0.154) |
| The calls less what conditions and quiet gaps predict | 691 | 0.41 | 0.193 (0.148–0.245) |
| Halves made of 2° by 2.5° map blocks, not of recordists (59 blocks) | 691 | 0.41 | 0.110 (0.089–0.132) |
| Halves made of 5° by 5° blocks (22 blocks) | 691 | 0.43 | 0.109 (0.082–0.149) |

Halves of map blocks ask more than halves of recordists: what is off the
line in one set of places must be off it the same way in another.

Each part of the interior by itself, then against the rest of the interior
(the part in one half, the rest in the other, so only a direction they share
counts):

| Part | Recordings, recordists | Along | Off, squared, by itself | Shared with the rest |
|---|---:|---:|---:|---:|
| Canada | 184, 91 | 0.39 | 0.155 (0.103–0.222) | 0.105 (0.084–0.126) |
| 42° to 49°N | 110, 59 | 0.52 | 0.143 (0.065–0.277) | 0.067 (0.028–0.100) |
| 36° to 42°N, west of 109°W | 63, 40 | 0.52 | 0.090 (−0.004–0.213) | 0.097 (0.062–0.130) |
| 36° to 42°N, east of 109°W | 231, 99 | 0.38 | 0.147 (0.085–0.218) | 0.089 (0.068–0.111) |
| South of 36°N | 103, 66 | 0.39 | 0.187 (0.100–0.299) | 0.116 (0.089–0.146) |

**Could not break it.** It is not the recordings near the lines, one archive,
one season or one city: the Canadian part, the Colorado side and the
Southwest leave the line in the same direction.

Nor is it another bird in the cut, as far as BirdNET's own species layer can
say. A raven or a magpie scores above 0.1 in one interior recording in a
thousand. Some species other than American Crow does in 15% of interior
recordings, 17% of the East's, 31% of California's and 34% of the coast's,
and most of that is BirdNET hearing a Fish Crow (11%, 14%, 25%, 17%). The
interior's American Crow score is where a blend of the two ends would put it
(0.07 of a spread above). Its Common Raven score is 0.39 of a spread above a
blend, third highest of all species, on a chance that averages 0.004; no
species is more than 0.40 above. With every recording dropped where any
other species reaches 0.02, the interior is still 0.33 off the line.

## 8. A blend of something else, or a bend

**Not a lean towards the coast, or towards any other region.** Off the flat
through the East, California and the Northwest coast the interior West is
0.129 squared (0.103 to 0.156); off the line alone, in that space, 0.129. Off
the flat through all five other regions it is 0.099 (0.070 to 0.124), which
is 0.31 of the California-to-East distance. Taking the Midwest, the South or
the Northeast alone as the eastern end gives 0.144, 0.172 and 0.115.

**Not a bend of the one dial.** A region half way along a dial that curves
would sit off the straight line with no feature of its own. If so,
recordings of the East and California that happen to fall mid-way should
rise in the interior's direction too. Lines and directions from the training
recordists, heights for held-out recordings, in California-to-East
distances:

| Place along the line | East | California | Interior West |
|---|---:|---:|---:|
| Below 0 | −0.04 (3,704 recordings) | | 0.27 (70) |
| 0 to 0.2 | 0.04 (1,749) | 0.20 (17) | 0.37 (150) |
| 0.2 to 0.4 | 0.06 (727) | 0.23 (53) | 0.34 (161) |
| 0.4 to 0.6 | −0.02 (278) | 0.11 (70) | 0.34 (122) |
| 0.6 to 0.8 | 0.00 (99) | 0.07 (109) | 0.34 (88) |
| 0.8 to 1 | −0.05 (46) | 0.07 (133) | 0.21 (54) |
| Above 1 | −0.09 (29) | −0.09 (345) | 0.17 (46) |

Eastern recordings stay flat wherever they fall. Californian ones that fall
towards the East do rise, to 0.2, on 70 recordings. A bend fitted on the two
ends explains 13% of the interior's height (3 to 21%).

In the seven measures, for what it is worth, the interior West sits at
California's end of the line (0.90, 0.76 to 1.06) and 0.46 off it (squared
0.21, 0.06 to 0.40). The measures separate the regions little, so this says
only that the interior is not half way there either.

**Could not break it.** The limit stands as the README has it: off the line
means not a straight-line blend in BirdNET's 1,024 numbers. What the feature
is, nobody has heard.

## 9. The second dial, with the place held out

California, the interior West, and the East as one class.

| Held out | One dial | Two | Gain | Interior told from the other two |
|---|---:|---:|---:|---:|
| Recordists, my dealing | 66.6% | 71.0% | 4.4 (2.5–6.2) | 0.74, 0.84 |
| Six dealings | | | 3.9 to 5.5 | |
| Map blocks of 2° by 2.5°, six dealings | 66.4% | 70.8% | 4.5 (3.4 to 5.3 across them) | 0.73, 0.84 |
| Blocks of 5° by 5°, six dealings | 65.2% | 68.1% | **2.9** (1.7 to 4.3 across them) | 0.73, 0.82 |
| States and provinces, one at a time | 62.4% | 66.0% | 3.6 (1.7–5.5) | 0.73, 0.82 |
| Archive A alone | 66.4% | 71.2% | 4.9 (2.6–7.4) | 0.74, 0.84 |
| Archive B alone | 63.8% | 72.1% | 8.4 (4.7–12.4) | 0.70, 0.84 |
| Interior and East 2° from any line | 66.4% | 71.8% | 5.4 (3.5–7.4) | 0.74, 0.85 |

**Changed it, a little.** With 5° blocks held out the gain averages 2.9
points, under the plan's bar of 3, and one dealing in six has an interval
that reaches zero. The ranking barely moves (0.73 to 0.82). The plan's second
condition, the distance off the line, does not depend on any of this.

## 10. Sounds that are no crow: the control 0623 did not run

The earlier audit cut up to three other loud sounds from each recording and
kept BirdNET's fingerprint of each. A crow's call and another loud sound in
the same twenty seconds share the recorder, the file, the place and its echo.
1,386 recordings by 860 recordists have one that BirdNET gives every crow
species less than 0.02: California 124, interior West 117, Northwest coast
131, Midwest 129, South 382, Northeast 503.

Six regions, models taught on those recordings and nothing else (32
directions, as the earlier audit used for this many):

| Shown | One dial | Five | Gain |
|---|---:|---:|---:|
| Their no-crow sounds | **18.7%** | **19.3%** | 0.6 (−2.7 to 4.2) |
| Their crow calls | 36.8% | 46.1% | 9.3 (5.7–13.2) |
| Their quiet gaps | 23.6% | 24.2% | 0.6 (−2.6 to 3.9) |
| Calls' gain less the no-crow sounds' | | | **8.7** (3.6–13.5) |
| No-crow sounds, read by models taught on every crow call | 21.1% | 23.9% | 2.8 (−0.3 to 6.2) |
| The same recordings' crow calls, read by those models | 39.3% | 50.6% | 11.4 (7.7–15.3) |
| Calls' gain less the no-crow sounds' | | | 8.6 (3.8–13.2) |

The bar for "no crow" at 0.005 gives 17.5% and 18.1% against 38.6% and 46.8%;
at 0.1, where some faint crows get in, 24.5% and 26.2% against 38.7% and
46.0%. The other sounds that BirdNET does call a crow (4,974 recordings) show
all of it: 39.3% and 47.6%, where the three chosen calls give 39.3% and
50.1%. With 64 directions on the 1,386 the no-crow sounds give 24.0% and
21.2% and the calls 38.6% and 45.0%.

California, the interior West and the East, 1,255 recordings:

| Shown | One dial | Two | Gain | Interior told from the other two |
|---|---:|---:|---:|---:|
| Their no-crow sounds | 39.4% | 40.3% | 0.9 (−4.3 to 6.3) | 0.57, 0.56 |
| Their crow calls | 61.3% | 65.0% | 3.6 (−0.3 to 7.5) | 0.62, 0.71 |
| No-crow sounds, read by models taught on every crow call | 39.0% | 40.3% | 1.3 (−3.0 to 5.4) | |
| Their crow calls, read by those models | 62.2% | 68.8% | 6.6 (2.8–10.3) | |
| Calls' gain less the no-crow sounds', the two ways | | | 2.7 (−3.8 to 9.3), 5.3 (0.1–11.0) | |

With 117 interior recordings this contest cannot settle the second dial. The
sharper test puts each kind of sound on the calls' own axes. In every fold
the line from the East's average to California's, and the direction in which
the interior West leaves it, come from the crow calls of the training
recordists. Held-out recordings then get a place along the line and a height
in that direction, for whatever is shown.

| Shown, same 1,255 or 1,386 recordings | California less East, along | Interior above the two ends | Coast above the two ends |
|---|---:|---:|---:|
| Crow calls | 0.85 (0.77–0.93) | 0.25 (0.18–0.32) | 0.79 (0.65–0.95) |
| Other sounds BirdNET calls a crow (515 and 541 of them) | 0.89 (0.75–1.02) | 0.28 (0.17–0.40) | 0.90 (0.59–1.25) |
| **No-crow sounds** | **0.18** (0.12–0.25) | **0.06** (0.01–0.12) | **0.15** (0.07–0.23) |
| Quiet gaps | 0.06 (0.04–0.09) | −0.01 (−0.05 to 0.03) | 0.00 (−0.04 to 0.03) |
| Quiet gaps, every recording | 0.07 (0.06–0.09) | 0.02 (0.00–0.03) | −0.01 (−0.03 to 0.01) |

**Could not break it.** A no-crow sound from the same recording carries a
fifth of the West-or-East dial, a quarter of the interior's own direction
and a fifth of the coast's. That is the share the earlier audit found for
West or East (60% where the calls give 82%), so the new dials are no more
"the recording" than the first one was. With the bar at 0.1 the shares rise
to two fifths, as faint crows come in.

**Changed one reading.** The README worries that in the gaps' own distances
the interior West is off the line too (squared 0.25). Two things take most
of the worry away. That figure is a share of a short line: squared and in
spreads it is 0.15 (0.05 to 0.27) for the gaps and 1.29 (0.99 to 1.60) for
the calls. And it is another direction: placed on the calls' own axes the
interior's gaps rise 0.02 where its calls rise 0.29. In the no-crow sounds'
own distances the interior is not off the line at all (−0.10 in spreads,
−0.41 to 0.33, against 0.55 for the same recordings' calls), though with a
line that short the test is weak.

Limits, as before: one recording in six has a no-crow sound, a loud caw may
carry an echo that a nearer sound does not, and nobody listened to any of
them.

## 11. The Northwest coast

| Check | Along | Off, squared | Off |
|---|---:|---:|---:|
| The author's | 1.01 | 0.74 (0.48–1.00) | 0.86 |
| Mine, a recordist one vote | 1.08 | 0.77 (0.60–0.95) | 0.88 |
| Halves made of 2° by 2.5° map blocks (33 blocks) | 1.00 | 0.61 (0.39–0.82) | 0.78 |
| Halves made of 5° by 5° blocks (13 blocks) | 1.06 | 0.47 (0.24–0.80) | 0.68 |
| Archive A alone (604 recordings) | 1.06 | 0.73 (0.54–0.92) | 0.85 |
| Archive B alone (100) | 1.10 | 1.05 (0.72–1.44) | 1.02 |
| Winter, spring, summer, autumn | 1.02 to 1.12 | 0.67, 0.68, 0.89, 0.77 | 0.82 to 0.94 |
| Sure crow and no other species above 0.1 (54 recordings) | 1.14 | 0.82 (0.41–1.47) | 0.90 |
| No other species above 0.02 (130) | 0.92 | 0.84 (0.56–1.27) | 0.92 |
| Off the flat through all five other regions | | 0.73 (0.56–0.89) | 0.85 |
| **Oregon, 42° to 46°N** (144 recordings, 79 recordists) | 0.94 | **0.13** (0.04–0.22) | **0.36** |
| **Washington, 46° to 49°N** (308, 144) | 1.21 | **1.29** (1.02–1.58) | **1.13** |
| **British Columbia and Alaska** (252, 102) | 1.01 | **1.02** (0.72–1.36) | **1.01** |

What the six-way model makes of the coast's recordings, recordist held out:

| | California | Interior West | Northwest coast |
|---|---:|---:|---:|
| Oregon | 37% | 19% | 34% |
| Washington | 16% | 5% | 76% |
| British Columbia and Alaska | 15% | 10% | 69% |

**Changed it.** The coast is off the line in every space, archive and
season, and its no-crow sounds carry a fifth of it. But "the Northwest coast"
as the region is drawn is two populations. From the Columbia north it is a
whole California-to-East distance off the line. Oregon west of 121°W is 0.36
off, like the interior West, and the model takes it for California as often
as for the coast. Some of the coast's distance is also places and not the
region: halves of 5° blocks give 0.68 where halves of recordists give 0.86.

0345 found the coast's roughness stepping at the same place: against the
East, 1.71 dB rougher on Oregon's coast side, 2.80 in Washington, 2.55 in
British Columbia, 3.26 in Alaska, "a step near the Columbia River, not a
slope". It noted that the former Northwestern Crow ran from Puget Sound
north. Nothing here tests that either. To BirdNET's species layer the
coast's calls are also less of an American Crow: its score is 0.6 of a
spread below where a blend would put it, and 9% of coast recordings reach
0.9 where 22 to 24% do elsewhere.

## 12. The map layers, with the place held out

`regionmaps.py` smooths each recording's six chances onto hexagons. The
chances come from models that never heard the recordist but did hear whoever
else recorded beside them. My chances and the author's correlate 0.97 and
name the same region for 84% of recordings. Smoothed by my copy of the
layer, mine match `map.json` (correlation 1.00, largest difference 0.015).

"Lift" is the chance a region's own recordists are given for it, less the
chance recordists elsewhere are given for it. With only the recordist held
out: California 0.51 against 0.07, interior West 0.39 against 0.12, Northwest
coast 0.64 against 0.05.

| The model never heard | Six regions | California lift kept | Interior West | Northwest coast |
|---|---:|---:|---:|---:|
| The recordist | 51.9% | 100% | 100% | 100% |
| … nor anyone in the 2° by 2.5° block | 50.5% | 97% | 97% | 97% |
| … nor anyone within 100 km of that block | 47.5% | 88% | 95% | 93% |
| The recordist nor anyone in the 5° by 5° block | 46.5% | 83% | 89% | 91% |
| … nor anyone within 100 km of that block | 45.5% | **81%** | **88%** | **86%** |
| The recordist nor anyone in the state or province | 44.7% | 62% | 91% | 94% |

Told from the rest falls from 0.94, 0.86 and 0.96 to 0.91, 0.82 and 0.93 in
the strictest row with blocks. California's 62% in the last row is not a
finding: leave the state out and 53 recordings are left to teach it. These
figures are floors, since a model that is denied a block also has less to
learn from.

The hexagon layers themselves, strictest row against recordist-held-out:
correlation 0.98, 0.99 and 0.99; average in the region's own hexagons 0.49 to
0.42, 0.33 to 0.31, 0.54 to 0.48; largest fall in any one hexagon 0.08, 0.05,
0.09. `audit/layers_place_held_out.json` has two such sets of layers on the
page's hexagons.

A region with several states, each state's recordists by models that heard
the state and by models that did not, chance of the region:

| Interior West | Recordists | Heard | Not | | Northwest coast | Recordists | Heard | Not |
|---|---:|---:|---:|---|---|---:|---:|---:|
| Colorado | 89 | 0.41 | 0.37 | | Washington | 100 | 0.69 | 0.66 |
| Alberta | 54 | 0.34 | 0.32 | | British Columbia | 88 | 0.70 | 0.70 |
| New Mexico | 42 | 0.43 | 0.44 | | Oregon | 71 | 0.34 | 0.28 |
| Arizona | 26 | 0.40 | 0.40 | | Alaska | 18 | 0.85 | 0.83 |
| Utah | 23 | 0.39 | 0.40 | | | | | |
| Idaho | 19 | 0.39 | 0.37 | | | | | |

There is some recognising of neighbours where recordings are thick. Coast
recordings with a hundred or more strangers' recordings within 25 km (36 of
them) get 0.76 for the coast with the recordist held out and 0.52 with the
block and 100 km held out; those with 20 to 99 (247) get 0.69 and 0.58.
California's thickest group goes from 0.52 to 0.45. The interior West is flat
at 0.37 to 0.41 however many neighbours a recording has.

**Could not break the layers. Changed what two of them show.**

- **The smoothing carries the coast inland.** Each hexagon against the plain
  average of the recordists who recorded inside it: the layers follow their
  own hexagons at 0.91, 0.87 and 0.86, and 7, 12 and 17 of 223 hexagons are
  more than 0.15 away. The worst are the coast layer east of the Cascades:
  49% where eight recordists near Spokane average 9%, 52% where ten in
  interior British Columbia average 20%, 52% where seven on the Columbia
  east of the Cascades average 20%. A fourth is inside the region as drawn:
  55% in central British Columbia at 54°N, where three recordists average
  12%. Interior Washington's own recordings are given interior West 32%,
  California 30% and Northwest coast 25%; the hexagons drawn there say coast
  48 to 56%. 300 km was not chosen for these layers. A map drawn without a
  recordist guesses their hexagon averages best at 150 km for California and
  the interior (0.52 and 0.25 of the differences, against 0.51 and 0.24 at
  300) and at 75 km for the coast (0.68 against 0.63).
- **The interior West layer is faint.** Its highest hexagon is 43% and its
  own hexagons average 33%, where an even guess among six is 17%. It is the
  likeliest region in 74% of its own hexagons. That is the truth of it and
  the page should not stretch the scale to hide it.

## 13. A blend in each bird, or a mix of birds

The README's table sorts recordists by their average chance of West and finds
six in ten of the interior's "sound western outright". I get the same table.
But a chance is a score put through a squashing curve, and it piles up near 0
and 1 for any crowd that straddles the middle. The place along the line
itself, held out, for every recording:

| | East | California | Interior West | A mix of the two ends, 41 to 59 |
|---|---:|---:|---:|---:|
| Average place along the line | 0.00 | 0.99 | 0.41 | 0.41 |
| Spread | 0.26 | 0.44 | **0.36** | 0.60 |
| Share between 0.2 and 0.8 | | | **54%** | 23% |

The East's own crowd moved to the interior's average would have 74% between
0.2 and 0.8, and California's 50%. The interior is one crowd about as spread
as California's, sitting in between. It is not some western recordings and
some eastern ones.

The README adds that a recordist's average is a few recordings, "so the
middle column is wider than the truth for all three". For the interior it is
the other way: 17% of its 217 recordists with one recording fall in the
middle column and 46% of the 57 with three or more. For California it is
10% and 2%, for the East 14% and 12%.

**Changed it.** Along the one dial the interior West is mostly in between,
recording by recording. That is one more reason the map's single dial reads
as a continuum there, and it does not touch the finding that the interior is
also off the line.

"The interior's 77% on the map" matches nothing I can compute. The model
behind the page gives the interior's recordings 67% on average and its
recordists 68%. The page's 42 interior hexagons average 73%, or 70% counted
by recordists, and run from 51% to 91%. The coast's 93% is right: its
recordings average 92.7%.

## 14. README against `results.json`

Every figure in the README's tables and sentences is the one in
`results.json`, rounded correctly, apart from the 77% above. The page's seven
`accent.dials.*` figures are those figures too.

One sentence says more than its figure: "a second dial tells it from
everything else far better than one does (0.74 to 0.84)". That is the
interior West told from California and the East, three classes. Told from
all five other regions it goes from 0.80 to 0.81 with a second dial and to
0.85 with five, by `results.json` itself.

## What I could not check

- What any dial is. Every direction here is a direction in BirdNET's numbers
  with a place's name on it. Nobody listened.
- Whether "off the line" in the fingerprint means off the line in the sound.
  BirdNET's numbers are not a straight-line picture of a call. The bend test
  (section 8) and the seven measures speak against a simple bend, and that is
  all.
- The second dial in the no-crow sounds, as a contest: 117 interior
  recordings is too few. The heights in section 10 stand in for it.
- Echo on the crow's own call, as in the earlier audit.
- Whether the coast's own part is the former Northwestern Crow. The break at
  the Columbia fits it and I tested nothing against a range.
- The split of the interior West is by latitude and longitude boxes I drew
  after seeing the counts.
- The Accents page itself. I read which figures it takes from here and
  nothing else of it.
- I did not run `run.py`, `regionmaps.py` or `regionchances.py`; they write
  into the folder or the cache. Every figure quoted from them I got by
  importing their classes or with my own code.

## README sentences to change

1. "Not audited: one session wrote and ran this." Point to this file.
2. "…a second dial tells it from everything else far better than one does
   (0.74 to 0.84)." Say "from California and the East". Among all six regions
   it is 0.80, 0.81 with two dials, 0.85 with five.
3. "The Pacific Northwest coast is further off still… as western as
   California along that one line and nearly a whole California-to-East
   distance away from it sideways." Add: from the Columbia north. Washington
   is 1.13 off and British Columbia with Alaska 1.01; Oregon west of 121°W is
   0.36 off and is called California (37%) as often as coast (34%). Along the
   line the coast is 0.75 to 1.46 depending on the space. With halves made of
   5° map blocks the whole coast is 0.68 off.
4. "The third adds the most." Say: in the order the dials come in. The best
   two directions for the guess reach 47.5% and the best three 50.6%, so the
   second adds 6.4 points and the third 3.1.
5. "Both of the plan's conditions are met." Add: the second dial's gain is
   2.9 points with 5° map blocks held out (4.5 with 2° blocks, 3.6 with
   states), and the distance off the line is 0.27 to 0.46 across spaces with
   16 directions or more, and nil in the 8 strongest.
6. "…has something that neither end has." It can say more: nor any of the
   other five regions. The interior West is 0.31 off the flat through all
   five, and it is off the line the same way in every part of the interior.
7. The section "A blend in each bird, or a mix of birds?". Replace the
   reading. On the dial itself 54% of the interior's recordings fall between
   0.2 and 0.8, where a mix would have 23%; its spread is 0.36 against
   California's 0.44, the East's 0.26 and a mix's 0.60. Drop "the middle
   column is wider than the truth for all three": for the interior, 46% of
   recordists with three or more recordings are in the middle and 17% of
   those with one.
8. "The interior's 77% on the map". The interior's recordings average 67%,
   its recordists 68%, its hexagons 73%.
9. "These come from models that never heard the recordist, not the place:
   California is its own region, so there is no leaving it out and still
   asking for it." Map blocks can be left out. With the 5° block and 100 km
   around it unheard, 81%, 88% and 86% of the three western layers' lift is
   kept and the layers correlate 0.98 to 0.99 with the ones drawn.
10. "California, the interior West and the Northwest coast each light their
    own ground." Add: the interior's layer tops out at 43% and averages 33%
    on its own ground; and the coast's layer reaches 49 to 52% on hexagons
    east of the Cascades whose own recordists average 9 to 20%, which is the
    300 km reach and not the sound.
11. "That none of it is the place… The audit's better control, other loud
    sounds from the same recordings, was not run here." It is run in section
    10. No-crow sounds from the same recordings: 18.7% through one dial,
    19.3% through five; their crow calls 36.8% and 46.1%. On the calls' own
    axes they carry 0.18 of West or East where the calls carry 0.85, 0.06 of
    the interior's own direction against 0.25, 0.15 of the coast's against
    0.79. The quiet gaps carry 0.06, −0.01 and 0.00.
12. "…in their own distances the interior West is off the California-to-East
    line as well (squared 0.25, 0.11 to 0.48)." Add: a share of a short line,
    0.15 in spreads against the calls' 1.29, and not the calls' direction.
13. "Whether the coast's own dial is roughness… Nothing here connects the
    two." Add that the coast's own part and 0345's roughness break at the
    same place, the Columbia.
14. "The Model layer shows the Northwest coast as the most western place and
    the interior West as partly western. Both are something else as well."
    True of the interior West everywhere, and of the coast from the Columbia
    north. And "The page says this part has had no second pass": it has had
    one now, and the page's seven figures from here stand as printed, with
    0.86 an average over a coast that is 0.36 off in Oregon and 1.0 to 1.1
    off north of it.
