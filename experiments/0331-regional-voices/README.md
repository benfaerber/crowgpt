# 0331 · Into how many regional voices do American Crow calls fall?

**Two, West and East, and the change between them is gradual.** Letting the
calls cut the map gave two groups and no more. Those groups predicted new
places worse than 0326's hand-drawn regions, and a map with no borders at all
predicted them best. So there are no dialect patches to name beyond a western
and an eastern voice.

**The West–East pitch gap was found again in Xeno-canto,** an archive no
earlier analysis had used: −1.68 semitones (95% interval −2.50 to −0.89, 12
western and 34 eastern people, p = 0.0002). 0326's audited figure was −1.28.

[Plan](PLAN.md) · [What was fixed before the outside check](LOCK.md) ·
[Results](results.json) · [Outside check](outside.json) ·
[Follow-up](exploratory.json) · 2026-12-17

## How well each way of drawing the map predicts a new place

8,759 recordings by 3,061 people, as 3,829 voices (one person in one 105 km
hexagon). Each map was fitted without a tile of four hexagons and without the
people who live there, then scored on them. Skill is the share of squared
error removed, over seven call measures. 3,421 voices were scored.

| Map | Skill | |
|---|---:|---|
| **No borders** (each place guessed from places within about 300 km) | **0.038** (0.024 to 0.057) | best |
| Six hand-drawn regions (0326) | 0.030 (0.014 to 0.051) | |
| Hand-drawn West, East and Pacific Northwest | 0.028 (0.013 to 0.049) | |
| Cut by the calls, two groups (planned) | 0.013 (0.006 to 0.022) | |
| Cut by the calls, three to ten groups | 0.017 to 0.026 | |
| Smoothed first, then cut in two (follow-up) | 0.017 (0.007 to 0.027) | |

| Comparison | Difference in skill |
|---|---:|
| Two groups beyond one | 0.0132 (0.0055 to 0.0220), accepted |
| Three groups beyond two | 0.0043 (−0.0008 to 0.0099), not accepted |
| Two data-drawn groups beyond six hand-drawn regions | −0.0166 (−0.0313 to −0.0058) |
| No borders beyond six hand-drawn regions | 0.0084 (0.0031 to 0.0140) |
| No borders beyond two data-drawn groups | 0.0250 (0.0151 to 0.0376) |
| Six hand-drawn regions beyond West, East and Pacific Northwest | 0.0019 (−0.0017 to 0.0056) |

By the plan's rules: two groups; the data-drawn groups are not better than
the hand-drawn ones, they are worse; and the borderless map beats both, so
any groups are a convenient cut of a gradual change.

Skill is small because people differ far more than places do. Where a
recording was made removed about 7% of the error in pitch and 11% in harmonic
contrast, and nothing in the time between calls.

| Measure | Skill of the borderless map |
|---|---:|
| Harmonic contrast | 0.111 (0.048 to 0.194) |
| Pitch | 0.071 (0.043 to 0.101) |
| Length | 0.028 (0.012 to 0.048) |
| Pitch change, second half | 0.017 (0.007 to 0.030) |
| Pitch change, first half | 0.013 (0.000 to 0.027) |
| Position of loudest moment | 0.007 (−0.002 to 0.017) |
| Time to the next call | 0.003 (−0.005 to 0.011) |

## The planned cut did not find West and East

Its two groups were a patch from New York and Pennsylvania down to the
Carolinas (797 people, about 672 Hz, shorter calls with stronger harmonics)
against everywhere else (2,412 people, about 637 Hz). That cut was driven by
harmonic contrast and length, not pitch, and it was not settled: with the
people drawn again a hexagon kept its group 66% of the time, and 95 of 233
hexagons kept it in at least 80% of draws. Xeno-canto people did not follow it
either (correlation 0.02, −0.23 to 0.21, with only six people in the patch).

The patch may be worth a look. It may also be Fish Crows, which live along
that coast, call higher and shorter, and are the species most often filed
under the wrong name. That was not tested.

## Follow-up: smoothing before cutting (exploratory)

Decided after the planned cut lost to hand-drawn regions, and run after the
map was locked. Each hexagon starts from the borderless map's value there, so
chance in small hexagons cannot steer the joins.

- **Cut in two, it finds West and East.** Every recording in California,
  Colorado, New Mexico, Utah, Arizona, Idaho, Wyoming, Montana, Oregon,
  Washington, British Columbia and Alberta falls on one side (923 people,
  about 626 Hz), and every one in Texas, Ontario, Florida, New York and
  Pennsylvania on the other (2,257 people, about 653 Hz). With the people
  drawn again, hexagons kept their side 99% of the time.
- **Cut in three, the Pacific Northwest coast separates** (373 people in
  British Columbia, Washington, Oregon and Alaska): pitch like the East, about
  650 Hz, but much weaker harmonics and longer calls. The rest of the West
  (597 people) is then about 611 Hz. Hexagons kept their group 98% of the
  time. Three groups predicted new places no better than two (0.0002, −0.0041
  to 0.0048).
- A fourth group, New England with eastern Canada, had no settled hexagon.
- By the same rule the answer is still two groups. Their skill is still below
  the six hand-drawn regions (−0.0129, −0.0276 to −0.0022) and below the
  borderless map (0.0213 below, 0.0115 to 0.0342). With six or more smoothed
  groups the skill matches the hand-drawn regions and stays below the
  borderless map.

## Outside check: Xeno-canto

Scored once, after `LOCK.md`. People who appear in neither other archive: 50
people, 154 recordings after five copies of the others' files were dropped.
Raw pitch, person averages, 0326's hand-drawn line.

| | West | East | Gap |
|---|---:|---:|---:|
| Xeno-canto, people in no other archive | 594 Hz (12 people) | 655 Hz (34 people) | −1.68 semitones (−2.50 to −0.89) |
| The two main archives, same code | 607 Hz (652) | 654 Hz (2,262) | −1.29 |

Dealing the 46 people at random 10,000 times gave p = 0.0002. The plan
expected about 14 and 37 people and a standard error near 0.7. It was 0.41,
because these people differ less from each other than the plan assumed.

## Controls

- **Borrowed calls.** Strangers' calls mixed into each recording's own
  background gave one group in all three sets, with negative skill for two
  (−0.004 to −0.005). Microphones and surroundings do not draw this map.
- **No geography.** With people dealt at random among places, two or more
  groups were accepted on 0 of 200 maps.
- **Planted groups.** The planned cut is blunt. A western group planted in
  pitch alone, at the size 0326 found, was accepted on about half the maps (44
  to 54%). A third group in the South was accepted on 18% of maps at half a
  person-to-person spread, and never at 0.2 or 0.3. So "two groups" is what
  this test can see, not a proof that there are only two.
- **Made-up maps** (`selftest.py`), before any real grouping: no groups found
  in noise, planted groups found, and a planted gradual change correctly
  scored better without borders. On maps with true sharp borders the
  borderless map still did about as well as the right groups, so this test
  can show a gradient but could not have proved borders.

## Limits

- The borderless map winning does not rule out a sharp border somewhere. It
  says no set of borders tried here describes the map better than none.
- Everything except the outside check reuses recordings that 0326 and 0330
  had already drawn. Scores are on left-out places, but the method was chosen
  by someone who had seen the map.
- The outside check has 12 western people. Its interval comes from drawing
  them again, which is rough at that size. The count by dealing does not have
  that weakness.
- The Pacific Northwest result is from the follow-up and is a description, not
  a test.
- Nothing here can tell learning from body size or ancestry.
- The planted-group control was run on the planned cut only.

## Departures from the plan

- The outside check has 50 people, 12 western and 34 eastern, where the plan
  counted about 52, 14 and 37 before copies were removed.
- `outside.py` stopped with an error on its first run, before reading any
  measurement, because 232 skipped files carry no fingerprint. It was fixed
  and then run once.
- After the planned run the description of the map moved into `describe.py`.
  `run.py` was run again and gave the same `results.json` and `map.json`.
- The smoothed cut is not in the plan.

## Running it again

With `crowgpt/.venv`: `selftest.py` (a minute and a half), `run.py` (a
minute, twelve processes for the controls), `follow.py` (a minute). It needs
0326's data folder and the outlines in `data/research/map-outlines/`.
`outside.py` refuses to score twice.

## What changed

- **The public page names two voices, western and eastern, and draws the map
  without borders.** No finer dialects are named. The Pacific Northwest coast
  is described as mixed, not as a third voice.
- **0326's western voice has now been seen in three archives.**
- **A pitch baseline should be read from the borderless map**, or from the
  simple West and East line, which the calls themselves redraw in the same
  place. Data-drawn clusters are not worth building into any model.
- The New York to Carolinas patch and Fish Crows there are worth one check
  before anyone trusts eastern call-type scores that lean on harmonic
  contrast or length.
