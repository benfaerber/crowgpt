# 0326 · Do American Crows that live near each other sound alike?

**Not neighbours in particular: what differs is the West from the East.**
Crows in California and the interior West call about 1.3 semitones lower than
eastern crows. Two recordings from within 5 km were no more alike than two from
25 to 200 km apart (difference 0.004, interval −0.020 to 0.030, both halves of
the map together).

*The [audit](AUDIT.md) changed this headline. It used to read "Yes, a little".*

The planned test did pass. In the held-out half, calls recorded by different
people within 5 km were more alike than calls recorded over 500 km apart, by a
correlation of **0.080** (95% interval 0.050 to 0.113, p = 0.0005, 1,166 people
in 91 map blocks) against a bar of 0.03. Strangers' calls mixed into the same
backgrounds gave 0.003, so microphones and surroundings do not explain it.

Two things limit it. The development half showed nothing under 5 km (0.003,
interval −0.037 to 0.046). Only 0.6% of random ways of cutting the map give
halves that far apart, so 0.080 is probably too high. Both halves together give
0.057 (0.032 to 0.083). And inside the East alone, with 1,108 people, the same
test gives 0.023 with an interval that includes zero (−0.007 to 0.051).

The **regional voice** appeared in both halves and both archives. The pitch gap
was about 1.4 semitones in the held-out half (near 605 Hz against 653 Hz) and
0.7 to 1.1 in development. A second way of reading pitch found it too. The
spacing between calls showed no region at all.

[Plan](PLAN.md) · [Choices locked before scoring](LOCK.md) ·
[Results](results.json) · [Follow-ups](exploratory.json) · 2026-12-16

## How it was measured

20,774 located recordings gave 8,823 with at least one clean, isolated call in
archives A (the Macaulay Library) and B (a second archive). Seven measures
were taken from each call: length, position of the loudest moment, pitch, the
change in pitch over each half, harmonic contrast, and time to the next call.
What season, hour, file format, noise and signal level could predict was
removed. Each person at each place and time of year became one value.

A score of 0.08 means that sharing a place accounts for roughly 8% of the
variation between recordings. The held-out 65% of the map was scored once.

## Main results, held-out half

| Comparison | Calls | Borrowed calls, same backgrounds |
|---|---:|---:|
| **Under 5 km minus over 500 km (planned test)** | **0.080** (0.050 to 0.113) | 0.003 (−0.009 to 0.017) |
| … inside archive A | 0.095 (0.058 to 0.136) | |
| … inside archive B | 0.084 (0.031 to 0.146) | |
| … one person from each archive | 0.092 (0.054 to 0.135) | |
| Under 5 km minus 25–200 km (S1) | 0.019 (−0.007 to 0.047), p = 0.07 | |
| 25–200 km minus over 1,000 km (S2) | 0.058 (0.036 to 0.087) | 0.004 (0.001 to 0.008) |

The planned test beat borrowed calls by 0.077 (0.043 to 0.111). All three
conditions of the bar were met.

Likeness falls smoothly with distance. The last two columns use BirdNET's
description of each call, cut out and placed in silence, after removing what
the recording's conditions and quiet gaps could predict.

| Distance | Person pairs | Seven measures | Development half | BirdNET view | BirdNET, borrowed |
|---|---:|---:|---:|---:|---:|
| under 1 km | 445 | 0.085 | −0.015 | 0.135 | 0.012 |
| 1–5 km | 2,073 | 0.068 | −0.002 | 0.112 | 0.003 |
| 5–25 km | 10,141 | 0.064 | 0.052 | 0.093 | 0.003 |
| 25–200 km | 39,002 | 0.049 | 0.035 | 0.074 | 0.000 |
| 200–500 km | 48,756 | 0.037 | 0.023 | 0.053 | 0.001 |
| 500–1,000 km | 57,482 | 0.020 | 0.012 | 0.033 | 0.000 |
| 1,000–2,000 km | 63,097 | 0.010 | 0.004 | 0.021 | 0.000 |
| over 2,000 km | 65,710 | −0.019 | −0.017 | −0.027 | 0.000 |

## Which part of the voice is regional

Within 200 km against over 1,000 km, held-out half:

| Measure | Likeness | |
|---|---:|---|
| Harmonic contrast | 0.179 (0.077 to 0.312) | regional |
| Pitch | 0.114 (0.072 to 0.160) | regional |
| Length | 0.048 (0.024 to 0.080) | slightly, absent in development |
| Pitch change, second half | 0.028 (0.008 to 0.049) | barely |
| Pitch change, first half | 0.020 (0.007 to 0.036) | barely |
| Position of loudest moment | 0.016 (−0.001 to 0.034) | no |
| **Time to the next call** | 0.003 (−0.007 to 0.013) | **no** |

| Region | People | Pitch |
|---|---:|---:|
| Interior West | 210 | 602 Hz |
| California | 227 | 606 Hz |
| Northeast | 837 | 653 Hz |
| South | 582 | 654 Hz |
| Midwest | 187 | 657 Hz |
| Pacific Northwest | 265 | 661 Hz, very mixed |

A map drawn from development people's pitch predicted the pitch of held-out
people at a correlation of 0.29 (0.22 to 0.35, p = 0.0005). The same map
predicted nothing about borrowed calls (−0.05). That is about 9% of the
variation between people. Any two crows in one place can still differ by far
more than the West differs from the East.

## The analyzer's call-type scores do drift

Scores from the shipped call-type head, conditions removed, in standard
deviations from the average person. Held-out half, 2,213 person-region values.

| Region | Alarm call | Begging |
|---|---:|---:|
| Pacific Northwest | −0.83 | +1.10 |
| California | −0.41 | +0.42 |
| Interior West | −0.11 | +0.04 |
| Northeast | +0.18 | −0.25 |
| South | +0.21 | −0.25 |
| Midwest | +0.33 | −0.19 |
| Share of variance on crow windows | 12.5% | 19.3% |
| Share on windows with no bird detected | 0.9% | 1.2% |

The shift survives removing the empty-window scores and all seven measures.
In a follow-up on the held-out half, the begging head passed 0.5 for 27% of
Pacific Northwest recordings from March to October and 1–2% in the East. From
November to February, when young crows have stopped begging, it still fired on
13% there and under 1% in the East (averaged over people). Some of those may be real. Nobody has listened to them.

## Controls

- **Background.** Borrowed calls are the main one, and they stayed near zero
  throughout. Pieces of the quiet gaps alone gave 0.041 in the BirdNET view.
  Calls gave 0.127, a difference of 0.085 (0.045 to 0.132).
- **Microphone tone and echo.** Tilting the spectrum by 6 dB per octave moved
  pitch by at most 0.05 of a standard deviation. The western shift is 0.64.
- **Same birds twice.** Leaving out pairs under 1 km gave 0.077.
- **The former Northwestern Crow.** Without the coastal Pacific Northwest the
  planned test gives 0.057 (0.029 to 0.088) and the regional one 0.039 (0.024
  to 0.058). About a third of the effect comes from there.
- **Other corvids.** Using only single calls that BirdNET names American Crow
  at 0.5 or more, the regional result is 0.057.
- **Season.** 0.062 from September to February and 0.056 from March to August.
- **One city.** Dropping any single 6° by 7.5° block leaves 0.072 or more.
- **Finding a known answer.** A made-up local accent holding 10% of the
  variance came back as 0.065 and passed the first condition every time. One
  of 5% came back as 0.034 and passed it 59% of the time. With none planted,
  none passed.

Holm-adjusted p: regional likeness 0.002, pitch map 0.002, call-type drift
0.002, BirdNET view 0.001, neighbours beyond region 0.07.

## Limits

- **The halves disagree at short range.** The gap between 0.003 and 0.080 is
  about 2.9 standard errors. Weighted by people, both halves together would
  give about 0.06. Much of the near signal also vanishes once each region's
  average is taken away: 0.034 (0.009 to 0.060) held-out and −0.019 in
  development.
- **This does not show learning.** Relatives, body size and subspecies vary
  over the same distances. Size alone is an awkward explanation, since the
  western subspecies is described as smaller, and smaller birds usually call
  higher. A published field guide also describes its voice as lower.
- **The species filter was not even-handed.** BirdNET had been run with
  location lists, so recordings with a Fish Crow were dropped in the East
  (2–5%) and almost never in the West. That is too few to move the eastern
  average by 1.4 semitones, but it could add a little.
- Regions may differ in what crows were doing, or in what people chose to
  record. Plain-call recordings alone gave the same regional result (0.071).
- The regional contrast was raised in importance after seeing development.
  The held-out half was untouched at that point.
- The p value for call-type drift shuffles people and ignores that neighbours
  resemble each other, so it is somewhat too small.

## Departures from the plan

Made before any comparison of places: one isolated call is enough (planned
three), near pairs may cross archives and adjacent seasons, twenty stand-ins
per partner, shorter files accepted. With three or more calls the planned test
gives 0.092. Made after development and before scoring: the ridge strength,
extra controls for S2, larger blocks for wide contrasts, the pitch map, and
the rule for call-type drift. Xeno-canto was too small and was left out
altogether, including from the drift table. The winter check of the begging head, the East–West comparison in semitones,
the Utah figure, dropping one block at a time and the region-mean analysis
came after scoring and are exploratory.

## Running it again

With `crowgpt/.venv`: `extract.py`, `measure.py`, `measure.py --embed`,
`channel.py`, `run.py development`, `run.py held-out`, `explore.py`. Three
processes, no GPU, about an hour and a half. The audit is `audit/primary.py`,
`attacks.py`, `pitch.py`, `gap.py`, `copies.py` and `begging.py`. It needs the embedding bank from
0229 and the archive names in this experiment's data folder.

## What changed

- **Pitch needs a regional baseline. Call spacing does not seem to.** Any rule
  using absolute pitch or harmonic contrast should compare western birds with
  western birds. Utah's own 20 people averaged 604 Hz, like the rest of the
  interior West. Spacing showed no regional likeness, so nothing here argues
  against reading the rhythm results in Utah. Whether the slowing within a run
  differs by region was not tested.
- **There is no case for a neighbourhood or family-level model.** A local
  accent worth 5% of the variation would have shown, and none did. There is
  also little case for a separate Utah call-type head. The interior West sits
  close to average on alarm and begging (−0.11 and +0.04 held-out, −0.28
  and +0.15 in development).
- **Begging scores from the coastal Pacific Northwest should not be trusted**
  until someone listens to a sample.
- Region belongs in the list of things to match or hold fixed when archive
  recordings are compared, beside recordist, season and crowd size.
