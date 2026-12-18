# Audit of 0331

**Verdict: weakened.** The West–East pitch gap in Xeno-canto stands. The
experiment's numbers reproduce. Three things it concluded from them do not
hold up: that there are two regional voices and no more, that the change
between them is gradual, and that the calls redraw the West–East line by
themselves.

Audited 2026-12-17 with new code in [`audit/`](audit/). That code shares
nothing with the experiment's except 0326's cached call measurements. It was
written from `PLAN.md`, not from the experiment's scripts. One file,
`crosscheck.py`, is the exception: it runs two of the findings below through
the experiment's own code, so they do not rest on the rebuild alone.

| Claim | Verdict |
|---|---|
| 1. The pitch gap is there again in Xeno-canto | **Stands** |
| 2. A map with no borders predicts best | Number stands, reading **weakened** |
| 3. Two groups, and data-drawn groups predict worse than hand-drawn ones | **Weakened** |
| 4. A smoothed cut redraws West against East and is stable | **Weakened** |
| 5. Order of events | **Holds**, with three notes |

Words used below:

- A **voice** is one person's recordings in one 105 km hexagon, averaged.
- A **tile** is a block of four hexagons. Tiles are left out of the fitting
  together with the people who live there, and the map is scored on them.
- **Skill** is the share of squared error a map removes on left-out tiles.
  Zero means the map says nothing about a new place.
- A **deal** is one way of sorting the tiles into ten folds.
- A **spread** is how much people in the same hexagon differ from each other.
  Planted differences are given in spreads.
- Intervals are 95%. For skill they come from drawing tiles again 2,000 times.
- The **West** is California and the interior West. The **East** is the
  Midwest, South and Northeast. The Pacific Northwest is neither, as in 0326.

## 1. The outside replication: stands

The claim: among Xeno-canto people who are in no other archive, western crows
call lower by 1.68 semitones (−2.50 to −0.89), 12 western and 34 eastern
people, p = 0.0002.

My code gives the same people and the same gap: 159 measured files by 52
people, 154 files by 50 people after the experiment's five copies, 12 western
and 34 eastern, 594 Hz against 655 Hz, **−1.68 semitones**.

**The interval.** Drawing people again gave −2.45 to −0.91. That method is a
little too narrow at this size: on made-up samples of 12 and 34 people drawn
from the main archives it covered the truth 93% of the time, not 95%. A t
interval that allows unequal spread covered it 96% of the time, and gives
**−2.53 to −0.84**. Zero is far outside both.

**The p value.** Two million random deals of the 46 people gave 0.0003 for a
gap this low, and 0.0006 for a gap this large in either direction. A test on
ranks gave 0.0014.

**Copies.** I compared every Xeno-canto file here with every file of the main
archives, 2,063,820 pairs, by the shape of the loudness trace. Four are
copies. The experiment dropped three of them. It kept the fourth, an eastern
file with one call, because its own matcher scored it 0.898 against a
threshold of 0.9. It also dropped two files my search does not call copies.
One of those is probably a copy too (same place, same day of the year, same
length). With my four and that one dropped instead: **−1.76 (−2.53 to
−0.99)**, 12 and 33 people.

**Are these people really outside?** Ten of the eastern people have a name
that looks like a name in the main archives: one name inside the other, or
the same surname with one first name a short form of the other. For six of
the ten, that name has crow recordings there within 1 km of the Xeno-canto
ones. None of the twelve western people has a look-alike. Three eastern
people recorded within 5 km and two days of a main-archive account. No
western person did.

**Who the twelve western people are.** They are spread out, and no one place
carries the gap.

| Where | Files | Pitch |
|---|---:|---:|
| California, around San Francisco Bay | 1 | 537 Hz |
| British Columbia, interior | 1 | 543 Hz |
| Washington, east slope of the Cascades | 3 | 569 Hz |
| Saskatchewan (103°W, at the edge of the West) | 2 | 573 Hz |
| Montana | 1 | 577 Hz |
| Nevada, four places | 4 | 581 Hz |
| California, central coast, and New Mexico | 16 | 593 Hz |
| British Columbia, interior | 1 | 619 Hz |
| California, central coast, and Colorado | 2 | 622 Hz |
| California, far south | 1 | 623 Hz |
| Arizona | 1 | 627 Hz |
| Colorado, Front Range | 1 | 673 Hz |

One person has 16 of the 34 western files. The test averages each person
first, so that person counts once.

**Every attack I tried.** All but the first row have my five copies dropped.
Intervals are from drawing people again.

| Variant | West and East people | Gap in semitones |
|---|---:|---:|
| As published (the experiment's copies) | 12, 34 | −1.68 (−2.45 to −0.91) |
| My copies | 12, 33 | −1.76 (−2.53 to −0.99) |
| Without the ten look-alike people | 12, 26 | −1.50 (−2.28 to −0.70) |
| Without people who had main-archive company | 12, 32 | −1.70 (−2.46 to −0.93) |
| Without the three people with files on both sides | 9, 30 | −1.48 (−2.23 to −0.66) |
| Each person's median file | 12, 33 | −1.84 (−2.61 to −1.04) |
| People with five or more calls | 10, 28 | −1.61 (−2.39 to −0.81) |
| California only | 4, 33 | −2.21 (−3.22 to −1.19) |
| Interior West only | 10, 33 | −1.27 (−2.21 to −0.30) |
| Without the two places at the edge of the West | 10, 33 | −1.63 (−2.48 to −0.80) |
| April to August | 8, 23 | −1.51 (−2.40 to −0.57) |
| September to March | 5, 18 | −2.11 (−3.26 to −1.05) |
| Files graded A | 4, 22 | −1.15 (−1.77 to −0.53) |
| Files graded B or lower | 10, 18 | −2.23 (−3.19 to −1.23) |
| No file where BirdNET also named a raven or another crow | 8, 26 | −1.74 (−2.57 to −0.87) |
| Conditions removed with a model fitted on the main archives | 12, 33 | −1.59 (−2.35 to −0.82) |
| Pitch read as the lowest partial (0326's audit) | 12, 33 | −1.24 (−2.26 to −0.02) |
| Pitch read from the period of the waveform (new here) | 12, 33 | −1.37 (−2.06 to −0.62) |
| Pacific Northwest counted as West | 23, 33 | −1.37 (−2.75 to −0.12) |

- Leaving out one western person at a time: −1.53 to −1.88. One eastern
  person: −1.61 to −1.76. One western state or province: −1.27 (without
  California) to −2.10 (without Colorado).
- The three people with files on both sides each call lower in their own
  western files: by 1.8, 3.4 and 3.0 semitones.
- By files instead of people the gap is −1.35 (34 and 89 files). No interval,
  because files of one person are not independent.
- The two other pitch readings give a smaller gap, about −1.3. The waveform
  reading gives a smaller gap in the main archives too (−1.03, −1.25 to
  −0.82). The lowest-partial reading only just excludes zero, and its t
  interval does not (−2.49 to 0.02).
- With the Pacific Northwest counted as West the gap is smaller and its t
  interval touches zero (−2.78 to 0.04). The low voice belongs to California
  and the interior West, as 0326 said, not to the whole West coast.
- Every Xeno-canto file here is an mp3, so file format cannot be compared.
- The main archives by my code: 607 Hz (654 people) against 654 Hz (2,266),
  −1.28 (−1.48 to −1.10).

**Why the standard error was 0.41 and not 0.7.** These people differ from each
other by 1.1 semitones (West) and 1.4 (East). People in the main archives
differ by 2.2 and 2.0. The README says this.

## 2. "A map with no borders predicts best": the number stands, the reading does not

The claim: the borderless map beats the six hand-drawn regions by 0.0084
(0.0031 to 0.0140) and beats any grouping, so the change is gradual.

**The number reproduces.** My rebuild has 8,775 recordings, 3,067 people and
3,834 voices, against 8,759, 3,061 and 3,829. It keeps eighteen files the
experiment dropped as copies under another name, and drops two it kept.

| | Experiment | Rebuild |
|---|---:|---:|
| No borders | 0.038 (0.024 to 0.057) | 0.037 (0.022 to 0.055) |
| Six hand-drawn regions | 0.030 (0.014 to 0.051) | 0.029 (0.013 to 0.051) |
| No borders beyond six regions | 0.0084 (0.0031 to 0.0140) | 0.0077 (0.0019 to 0.0133) |
| No borders beyond West, East and Pacific Northwest | not given | 0.0094 (0.0028 to 0.0154) |
| No borders beyond two data-drawn groups | 0.0250 (0.0151 to 0.0376) | 0.0241 (0.0144 to 0.0365) |

**It is not a leak.** The reach is chosen inside the fitting tiles, in the
experiment's code and in mine. It came out at 300 km in all 50 fits. Merging
people more strictly (one shared day, or a look-alike name) leaves the lead at
0.0079 (0.0020 to 0.0137). Dropping 311 files that might be copies (any two
people's files nearby whose loudness traces are alike at 0.7 or more, and the
experiment's own twenty) leaves it at 0.0070 (0.0015 to 0.0123). Twenty other
deals give 0.0082 (0.0024 to 0.0140). No single tile carries it: without each
tile in turn it is 0.0059 to 0.0087.

**But the lead comes from places within about 100 km.** When fitting voices
close to a left-out voice are also left out, the lead goes:

| Fitting voices left out | No borders beyond six regions |
|---|---:|
| None (as published) | 0.0077 (0.0019 to 0.0133) |
| Within 25 km | 0.0074 (0.0016 to 0.0131) |
| Within 50 km | 0.0061 (0.0001 to 0.0117) |
| Within 100 km | 0.0003 (−0.0102 to 0.0078) |
| Within 150 km | −0.0014 (−0.0142 to 0.0077) |
| Within 250 km | −0.0027 (−0.0159 to 0.0074) |
| Hexagons bordering the left-out tile | −0.0039 (−0.0185 to 0.0069) |
| Tiles four times the size | 0.0020 (−0.0087 to 0.0097) |

The 100 km row removes only 7% of the fitting voices. The experiment's own
code says the same: 0.0018 (−0.0078 to 0.0087) at 100 km, and −0.0036
(−0.0182 to 0.0069) without bordering hexagons. So the borderless map wins by
filling a place in from its near neighbours, which region averages cannot do.
Further than about 100 km it knows no more than the six regions.

**It is carried by pitch.** By measure, the lead is 0.029 in pitch (0.010 to
0.050) and 0.015 in length (−0.002 to 0.035). The other five are within 0.004
of zero. Without pitch the lead is 0.0037 (−0.0014 to 0.0089).

**It holds at one reach only.** With the reach fixed: 150 km 0.0003 (−0.0098
to 0.0092), 300 km 0.0077, 600 km 0.0018 (−0.0066 to 0.0086), 1,200 km
−0.0070 (−0.0199 to 0.0027).

**Keeping the border loses nothing.** I gave the hand-drawn maps the same
smoothing: keep the border between West, East and Pacific Northwest, and
smooth at 300 km inside each. That map scores 0.038 (0.022 to 0.059). The
borderless map minus it is **−0.0013 (−0.0041 to 0.0015)**. With the six
regions kept and smoothed inside: 0.0002 (−0.0033 to 0.0041). So "better than
any grouping" is true of plain group averages only. A grouping that is allowed
to vary inside its borders predicts as well.

**Nothing here looks at the border itself.** Only 92 of the 3,431 scored
voices are within 300 km of the hand-drawn line at 102°W. On those the six
regions score 0.035 and the borderless map 0.031. All of the lead comes from
voices farther from the line.

**The plan's rule cannot carry "gradual".** The plan said: if the borderless
map beats the accepted groups, the groups are a convenient cut of a gradual
change. I made the same comparisons on maps with a known answer (people dealt
at random among places, then pitch lowered by 0.64 spreads in part of the
map, 100 maps each). "Beats" means an interval above zero, as in the plan.

| Planted map | Borderless beats the two data-drawn groups | Borderless beats six regions |
|---|---:|---:|
| Nothing planted | 95% of maps | 88% |
| Gradual: pitch falls from 92°W to 112°W, no border | 50% | 54% |
| Sharp: everything west of 102°W lowered at once | 9% | 5% |
| Sharp: California and the interior West lowered, Pacific Northwest not | **85%** | 0% |

The last row is the shape 0326 found. On it the borderless map beats the two
data-drawn groups on 85 of 100 maps, though the planted border is perfectly
sharp. The cut cannot find that shape (section 3), so its groups are the
wrong ones, and a smooth map does better than wrong groups. That is the
situation on the real map too: the planned cut's two groups were not West and
East. So the borderless map beating them says nothing about a gradual change.

The first row shows the other comparison is not a test of borders either:
with nothing planted the borderless map "beats" the six regions on 88 of 100
maps, by a median of 0.0017, only because six averages fitted to noise lose a
little more. The real lead of
0.0077 is several times the median lead on any kind of planted map (0.0017 at
most). A West–East difference in pitch does not produce it, sharp or gradual.
A likeness between near neighbours does.

So the data show a difference between West and East, and a likeness between
places within about 100 km. They do not show whether the change from West to
East is sharp or gradual.

## 3. "Two groups, and they predict worse than hand-drawn regions": weakened

**The table reproduces.**

| | Experiment | Rebuild |
|---|---:|---:|
| Two groups (planned cut) | 0.013 (0.006 to 0.022) | 0.013 (0.004 to 0.023) |
| Three groups | 0.017 (0.008 to 0.029) | 0.017 (0.006 to 0.030) |
| Six groups | 0.026 (0.011 to 0.048) | 0.026 (0.011 to 0.046) |
| Ten groups | 0.026 (0.011 to 0.047) | 0.025 (0.009 to 0.046) |
| Two groups beyond one | 0.0132 (0.0055 to 0.0220) | 0.0129 (0.0039 to 0.0233) |
| Three groups beyond two | 0.0043 (−0.0008 to 0.0099) | 0.0041 (−0.0002 to 0.0096) |
| Two groups beyond six hand-drawn regions | −0.0166 (−0.0313 to −0.0058) | −0.0165 (−0.0303 to −0.0065) |
| Two smoothed groups | 0.017 (0.007 to 0.027) | 0.017 (0.007 to 0.028) |
| Three smoothed groups beyond two | 0.0002 (−0.0041 to 0.0048) | −0.0003 (−0.0047 to 0.0042) |
| Two smoothed groups beyond six regions | −0.0129 (−0.0276 to −0.0022) | −0.0122 (−0.0262 to −0.0013) |

**The rule was applied as the plan states.** Two beat one, three did not beat
two, so the answer by the rule is two. The same holds for the smoothed cut.

**The count of two depends on the deal.** The plan used five deals of the
tiles. I ran the planned cut on twenty other sets of five deals. The rule
accepted four groups in eleven sets, two in six, and one, three and six in one
each. On the plan's own deals, with people merged more strictly, it accepted
three or four. The smoothed cut is steadier: two groups in 18 of 20 sets,
three in the other two.

**"Worse than hand-drawn" compares two groups with six.** At the same count
the two kinds of map are level:

| Comparison | Difference in skill |
|---|---:|
| Two data-drawn groups beyond six hand-drawn regions | −0.0165 (−0.0303 to −0.0065) |
| Three data-drawn groups beyond hand-drawn West, East and Pacific Northwest | −0.0106 (−0.0197 to −0.0039) |
| Six data-drawn groups beyond six hand-drawn regions | −0.0029 (−0.0089 to 0.0031) |
| Six smoothed groups beyond six hand-drawn regions | 0.0000 (−0.0064 to 0.0065) |

The hand-drawn three do beat the data-drawn three. Data-drawn groups never
beat the hand-drawn regions at any count, so the README's advice not to build
on them is fair. Two groups stayed below the six regions in every variant I
ran (−0.0145 to −0.0204).

**The planted-group control was misread, and the cut is blunter than the
README said.** The README said a western group planted in pitch alone was
accepted on 44 to 54% of maps. Those maps also had the South raised. With the
western group alone:

| Planted map | Planned cut, experiment's code | Planned cut, my code | Smoothed cut, my code |
|---|---:|---:|---:|
| Nothing planted | 0 of 200 | 0 of 100 | 0 of 100 |
| West lowered by 0.64 spreads | **6 of 50** | **7 of 100** | 33 of 100 |
| The same, and the South raised by 0.2 | 22 of 50 | 14 of 50 | |
| The same, and the South raised by 0.5 | 27 of 50 | 31 of 50 | |
| Everything west of 102°W lowered at once | | 100 of 100 | 100 of 100 |
| Gradual fall from 92°W to 112°W | | 92 of 100 | 100 of 100 |

Each cell is the number of maps on which a second group was accepted. The
rows with the South use two deals, as the experiment's controls did. The
others use five.

So the planned cut would have missed 0326's own western voice about nine
times in ten. It finds a block that takes in the whole West coast, sharp or
gradual. It does not find a western group with the Pacific Northwest left
out, which is the shape the pitch data have. "Two groups and no more" is
therefore not a finding about crows. The README's own caution said this. Its
headline did not.

**Two smaller points.**

- The README said the planned cut "was driven by harmonic contrast and length,
  not pitch". Its two groups differ in pitch as much as in the other two: 672
  Hz against 637 Hz, 0.46 spreads, against 0.44 in length and 0.49 in harmonic
  contrast. What is true is that only harmonic contrast predicted left-out
  places with those two groups: 0.061 (0.014 to 0.110), against 0.010 (−0.020
  to 0.039) for pitch.
- The borrowed-calls control reproduces: one group in all three sets, skill
  of two groups −0.003 to −0.006. So does the no-geography control: 0 of 100
  maps for either cut.

## 4. The smoothed cut: weakened

**The description reproduces.** Cut in two: 924 people at 626 Hz in the West
and 2,261 at 653 Hz in the East (README: 923 and 2,257). Every state the
README lists falls where it says, except two of 858 Texas recordings. Cut in
three: a Pacific Northwest coast group of 353 people at 651 Hz with much
weaker harmonics (0.85 spreads below average) and longer calls (0.32 above),
and the rest of the West with 612 people at 611 Hz (README: 373 and 597). The
three-way border moved by four hexagons between the experiment's table and
mine, which differ by twenty recordings out of 8,759.

**"Stable" depends on what is drawn again.** The README drew people again.
Places are the fairer unit, since the question is whether the border would
fall in the same place on another sample of the map.

| Drawn again | Two groups: same side | Three groups: same group |
|---|---:|---:|
| People (as published) | 99.3%, 233 of 233 hexagons settled | 98.2%, 218 of 233 |
| Hexagons | 96.8%, 202 of 233 | 90.4%, 184 of 233 |
| Tiles | 96.6%, 208 of 233 | 88.3%, 166 of 233 |
| Blocks of four tiles | 94.7%, 197 of 233 | 89.1%, 184 of 233 |

A hexagon is settled if it keeps its group in 80% of draws. In the worst
twentieth of draws by tile, 85% of hexagons kept their side with two groups
and 66% kept their group with three.

**The cut's West is not the pitch gap's West.** All 353 Pacific Northwest
voices are on the western side of the two-group cut. 0326's West leaves the
Pacific Northwest out, and its pitch is like the East (651 Hz). So the
two-group cut is the whole West coast and mountains against the rest. By
person averages its pitch difference is 0.9 semitones (622 against 655 Hz).
The hand-drawn West and East differ by 1.3 (607 against 654 Hz).

**The line falls where the map is thin, whatever the calls say.** The cut is
the same to within 0.1% of people when pitch is left out, with pitch alone,
with any one measure left out, smoothed at 150 or 600 km, and with conditions
not removed. Only two settings moved it: harmonic contrast alone (92% of
people on the same side) and leaving California out (91%). I then ran it on
twenty maps with no border:

| Map | Voices on their hand-drawn side | Same side when people are drawn again |
|---|---:|---:|
| The real map | 99.9% | 99.3% |
| No geography at all | 84% (61% to 99.9%) | 84% (73% to 91%) |
| A straight west-to-east slope in pitch, no border anywhere | 99.9% (77% to 99.9%) | 94% (84% to 99%) |

Figures are the median and the range over the twenty maps. The slope lowers
pitch by 0.64 spreads from the east edge of the map to the west edge, evenly.
A slope with no border gives a cut along the same line, and nearly as stable. The join map is
thinnest on the plains, where few people record, so a two-way cut falls there.
"The calls themselves redraw the line in the same place" is therefore no
evidence that the line is real, and "stable" is no evidence of a border.

**The third group.** The smoothed cut's three groups add nothing to
prediction (−0.0003, −0.0047 to 0.0042). The README says so, and calls the
Pacific Northwest result a description, not a test. That is the right
weight for it.

## 5. Order of events: holds, with three notes

| Commit | Time | What it holds |
|---|---|---|
| 376f1558 | 18:58:06 | `PLAN.md` alone |
| 2e762186 | 19:07:34 | `LOCK.md`, all code, `results.json`, `map.json` |
| f49d3875 | 19:07:58 | `outside.json`, and a five-line fix to `outside.py` |
| b152fa08 | 19:12:37 | `README.md`, the follow-up and its files |

- `PLAN.md` came before any result. `LOCK.md` came before `outside.json`, by
  24 seconds. `PLAN.md`, `LOCK.md`, `results.json`, `map.json` and
  `outside.json` have not changed since they were first committed.
- **Note 1.** The code was first committed with the results, not with the
  plan. So git cannot show that the code was fixed before the results were
  seen. What I can say is that code written from `PLAN.md` alone gives the
  same numbers.
- **Note 2.** One departure note was wrong. Before copies were removed there
  were 52 people, 12 western and 36 eastern by the rule the test uses. The
  README said 14 and 37, the plan's rough count.
- **Note 3.** One of the plan's two hand-drawn rivals, 0326's West, East and
  Pacific Northwest, was chosen after 0326's results on these same
  recordings. So it is not a rival drawn in advance. My map with that border
  kept and smoothed inside (section 2) shares the weakness. 0326's six
  regions were committed before its comparisons, so they are a fair rival,
  and the map with those six kept and smoothed inside gives the same answer.
- The fix to `outside.py` is as the README says. The first run failed while
  dropping copies, before any pitch was computed.
- I found no earlier analysis of Xeno-canto by region, in experiments 0320 to
  0330 or in the session's scratch files. The plan counted Xeno-canto people
  by side, as it says.
- The README lists the other departures. The planted control was run as
  planned, with two planted groups on every map. The README's mistake was in
  how it read that control (section 3).

## The README against the json files

Every number in the README's tables matches `results.json`,
`exploratory.json` or `outside.json`. Three things did not match:

- The row "the two main archives, same code" (607 Hz, 654 Hz, −1.29) is in no
  json file. My code gives the same to within rounding.
- The planted-group figures were for a different map than described (section
  3).
- "Driven by harmonic contrast and length, not pitch" (section 3).

`selftest.py` gives what the README says when run again: no groups in noise,
planted groups found, a planted gradient scored better without borders, and
on planted sharp borders the borderless map did as well as the groups or
better.

## What the audit changed in README.md

- The headline. It no longer says the change is gradual, or that there are no
  dialect patches beyond two.
- The conclusion under the skill table, and the first limit, now say what the
  borderless map's lead depends on.
- The description of the planned cut ("driven by").
- The smoothed cut: stability by place, the Pacific Northwest on the western
  side, and the no-border maps.
- The outside check: the kept copy, the look-alike names, the t interval.
- The planted-group control.
- The departure note on 14 and 37 people.
- "What changed": the borderless map is a way of drawing, not a finding of a
  gradient, and the line is 0326's, not one the calls redraw.

No number from the experiment's own runs was changed.

## What I could not check

- Anything run by hand before the plan was committed. The plan says counting
  and tests on made-up maps happened then. Git shows nothing of it.
- Whether any Xeno-canto pitch was looked at by region before `LOCK.md`,
  other than by reading the files, which show none.
- Whether the ten look-alike names are the same people. The gap holds without
  them, so it does not matter for the result.
- Whether places within 100 km sound alike because the crows do, or because
  nearby recordings share something else: a city's noise, a popular site, a
  local habit of recording. The buffer shows the scale, not the cause.
- Species. BirdNET's flags are the only check that a file is not a raven or a
  Fish Crow. The mid-Atlantic patch of the planned cut, which the README
  suspects of Fish Crows, was not examined.
- File format in Xeno-canto, since all files are mp3.
- The call measurements themselves. I used 0326's cached measures, as the
  task allowed. Only pitch was read again from the audio, by a new method.
- Why Xeno-canto people differ from each other less than main-archive people.
- Learning, body size and ancestry cannot be told apart here.

## Files

| File | What it does |
|---|---|
| `crowtable.py` | Own loader: recordings, people, conditions removed, hexagons |
| `tracecopies.py`, `copies.json` | Search for copies of main-archive files among the Xeno-canto files |
| `maincopies.py` | Possible copies between people inside the main archives |
| `secondpitch.py` | Pitch read from the period of the waveform |
| `outside_check.py`, `outside-audit.json` | Section 1 |
| `leftout.py` | Own left-out-places scoring, cuts and maps, from `PLAN.md` |
| `skilltable.py`, `skill-audit.json` | Sections 2 and 3 |
| `plantedmaps.py`, `planted-audit.json` | Maps with a known answer |
| `smoothcut_check.py`, `smoothcut-audit.json` | Section 4 |
| `crosscheck.py`, `crosscheck.json` | Two findings through the experiment's own code |

Run with `crowgpt/.venv/bin/python` from `audit/`, in this order:
`tracecopies.py`, `maincopies.py`, `secondpitch.py`, then the others. The
longest are `tracecopies.py` and `plantedmaps.py`, about ten minutes each on
six to eight processes.
