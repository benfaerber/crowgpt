# 0623 · Is place one dial or several?

**Several: three dials carry nearly all of it. And the interior West is not
a blend of California and the East.** It sits 0.41 of the way from the East
to California and a third of that distance off the line between them, and a
second dial tells it from California and the East far better than one does
(0.74 to 0.84). The Pacific Northwest coast is further off still, from the
Columbia north. The Model layer on the Accents page calls the coast 93%
western; Washington, British Columbia and Alaska are as western as
California along that one line and a whole California-to-East distance away
from it sideways. Oregon's coast is not: it is 0.36 off, where the interior
West is.

[Plan](PLAN.md) · [Results](results.json) · [Per-hexagon chances](map.json)

Ben, looking at the Model layer: it reads as a continuum, and one dial would
call French 70% Spanish. Is there a way to break it down further?

[Audited](AUDIT.md) on 2026-12-19 by a separate agent with its own folds,
dials, reader, distance estimator and scoring: **stands, with four readings
changed**. Both headline claims survived everything it tried. The changes
are marked "audit" below and listed under "What the audit changed".

## How many dials

A model with r dials sees a recording only through the r directions along
which the region averages differ most. Six regions drawn as lines on a map
(0326's), 8,759 recordings, models that never heard the recordist, balanced
accuracy. A coin among six is 17%.

| Dials | 1 | 2 | 3 | 4 | 5 | Every direction |
|---|---:|---:|---:|---:|---:|---:|
| The calls | 40.6% | 44.0% | 49.2% | 50.0% | 51.7% | 52.4% |
| The calls less the recording | 36.4% | 40.3% | 45.9% | 46.7% | 48.4% | 49.2% |
| The quiet gaps, no crow in them | 22.5% | 24.7% | 24.1% | 25.7% | 26.0% | 26.4% |
| The calls, labels dealt at random | 16.5% | 16.8% | 16.5% | 16.9% | 16.6% | 16.5% |

Five dials beat one by 11.1 points (9.3 to 12.9) and two beat one by 3.4
(2.0 to 4.8). The third adds the most in the order the dials come in, and
that order is not a fact about place (audit): the best two directions for
the guess reach 47.5% and the best three 50.6%, so the second adds 6.4
points and the third 3.1. After three there is little left, and by distance
the first three hold 76%, 16% and 7% of what separates the regions.

The audit's own models got 40.3% through one dial and 50.9% through five,
a gain of 10.6 (8.8 to 12.4). No single direction does it: the best one for
the six-way guess gets 41.1% and the page's West-or-East dial 37.0%. The
gain is 7.9 (6.0 to 9.8) with 5° map blocks held out and 8.0 with states.

The quiet gaps gain 3.4 points from extra dials (1.7 to 5.2). The calls gain
7.7 more than that (5.3 to 10.1), and keep their gain with the recording's
conditions and gaps taken out.

How well each region is told from the other five (the chance one of its
recordists scores higher on it than a recordist from elsewhere):

| Dials | California | Interior West | Northwest coast | Midwest | South | Northeast |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.92 | 0.80 | 0.96 | 0.64 | 0.68 | 0.70 |
| 2 | 0.94 | 0.81 | 0.96 | 0.65 | 0.68 | 0.72 |
| 5 | 0.94 | 0.85 | 0.96 | 0.70 | 0.80 | 0.79 |

The first dial is West against East and it already finds the two coasts of
the West. The later dials are what find the South and the Northeast.

## The interior West

California, the interior West, and the East as one class. A coin is 33%.

| | One dial | Two dials | Gain |
|---|---:|---:|---:|
| The calls | 66.8% | 71.3% | 4.5 (2.6 to 6.5) |
| The calls less the recording | 62.9% | 69.6% | 6.6 (4.4 to 8.7) |
| The quiet gaps | 45.0% | 44.8% | −0.3 (−2.4 to 2.0) |
| Interior West told from the other two, calls | 0.74 | 0.84 | |

Where it sits, from distances between region averages estimated on two
halves of the recordists:

| | Along the line, 0 the East and 1 California | Off the line, in California-to-East distances |
|---|---:|---:|
| Interior West | 0.41 (0.37 to 0.46) | 0.34 (squared 0.11, 0.09 to 0.14) |
| Northwest coast, not planned | 1.01 (0.95 to 1.10) | 0.86 (squared 0.74, 0.48 to 1.00) |

Both of the plan's conditions are met. So the interior West is nearer the
East than California along the one dial the page shows, and has something
that neither end has, nor any of the other five regions: it is 0.31 off the
flat through all five, and off the line the same way in each of five parts
of the interior (audit).

What the audit added to this:

- A blend it planted, real California and East recordists mixed 41 to 59,
  came out on the line twenty times of twenty by my estimator and by its
  own (squared distance off −0.005 and −0.001).
- Its estimator, sharing nothing with mine, puts the interior West 0.43
  along and 0.34 off (squared 0.115, 0.088 to 0.145).
- **The second dial is weaker with the place held out.** The gain among the
  three classes is 4.4 with recordists held out, 4.5 with 2° blocks, 3.6
  with states and 2.9 with 5° blocks (1.7 to 4.3 across six dealings),
  which is under the plan's bar of 3. The distance off the line does not
  depend on that.
- **"A third" depends on the space.** The interior West is 0.27 to 0.46 off
  the line in spaces of 16 directions or more and 0.29 in the raw 1,024
  numbers. In the 8 strongest directions it is on the line (squared 0.014,
  −0.001 to 0.034).
- **The coast is two populations.** Oregon west of 121°W (144 recordings) is
  0.36 off the line (squared 0.13, 0.04 to 0.22) and the six-way model
  calls it California 37% of the time and coast 34%. Washington is 1.13 off
  and British Columbia with Alaska 1.01. The 0.86 in the table is an
  average of the two; with halves made of 5° map blocks the whole coast is
  0.68 off. Along the line the coast is 0.75 to 1.46 depending on the
  space.

Squared distances between the six, for the shape of it:

| | California | Interior West | Northwest coast | Midwest | South | Northeast |
|---|---:|---:|---:|---:|---:|---:|
| California | | 4.9 | 8.0 | 11.1 | 11.4 | 10.8 |
| Interior West | 4.9 | | 12.3 | 3.6 | 5.0 | 2.9 |
| Northwest coast | 8.0 | 12.3 | | 19.8 | 20.3 | 18.6 |
| Midwest | 11.1 | 3.6 | 19.8 | | 0.6 | 0.3 |
| South | 11.4 | 5.0 | 20.3 | 0.6 | | 1.0 |
| Northeast | 10.8 | 2.9 | 18.6 | 0.3 | 1.0 | |

The East is nearly one point. The West is three, and the interior West is
closer to the Northeast than to California.

## A blend in each bird, or a mix of birds? (not planned)

Each recordist's average chance of West from the page's model:

| | Recordists | Sound eastern (under 35%) | In between | Sound western (over 65%) |
|---|---:|---:|---:|---:|
| California | 325 | 2% | 8% | 90% |
| Interior West | 340 | 17% | 23% | 60% |
| The East | 2,262 | 78% | 15% | 7% |

**I read this table wrong, and the audit corrected it.** I took it to mean
the interior is a mix of birds: six in ten western outright, one in six
eastern. A chance is a score put through a squashing curve, so chances pile
up at 0 and 1 for any crowd that straddles the middle. On the dial itself
54% of the interior's recordings fall between 0.2 and 0.8, where a mix of
the two ends would have 23%, and the interior's spread is 0.36 against
California's 0.44, the East's 0.26 and a mix's 0.60. It is one crowd
sitting in between, about as spread as California's. My remark that the
middle column is wider than the truth was backwards for the interior: 46%
of its 57 recordists with three or more recordings are in between, and 17%
of the 217 with one.

The "77%" I gave for the interior on the map has no source. Its recordings
average 67% West, its recordists 68% and its hexagons on the page 73%.

## The picture

`regionmaps.py` draws the chance of each region on the page's hexagons, and
`map.json` keeps the numbers. California, the interior West and the
Northwest coast each light their own ground. Midwest, South and Northeast
are three shades of one East, with the South strongest along the Gulf and
the Northeast in the Maritimes. These come from models that never heard the
recordist but did hear whoever recorded beside them.

I wrote that the place could not be left out, since California is its own
region. Map blocks can be (audit). With the recording's 5° block and 100 km
around it never heard, California keeps 81% of its lift, the interior West
88% and the coast 86%, and the layers correlate 0.98 to 0.99 with the ones
drawn. So the layers are not the model recognising a recording's
neighbours, though where recordings are thick there is some of that: coast
recordings with a hundred strangers' recordings within 25 km fall from 0.76
to 0.52.

Two things the picture gets wrong (audit):

- **The 300 km reach carries the coast inland.** `map.json` paints 49 to 52%
  Northwest coast on hexagons east of the Cascades whose own recordists
  average 9 to 20%. Interior Washington's own recordings are given interior
  West 32%, California 30% and coast 25%. A map drawn without a recordist
  guesses their hexagon best at 75 km for the coast (0.68 of the
  differences, 0.63 at 300 km) and at 150 km for California and the
  interior (0.52 and 0.25, against 0.51 and 0.24).
- **The interior West's layer is faint**: 43% at its highest hexagon and 33%
  on its own ground, the likeliest region in 74% of its own hexagons.

`map.json` and the picture are left as they were audited, at 300 km. The
Accents page draws its own, at the distances above.

## What this does not show

- **What the dials are.** A dial is a direction in 1,024 numbers along
  which regions differ. Breaking the map down by region gives each layer the
  name of a place, not of a sound.
- **How many accents there are.** Six regions can show five dials at most,
  and the regions are lines I drew. Three is how many these six need.
- **That none of it is the place.** The quiet gaps guess the region 26% of
  the time, and in their own distances the interior West is off the
  California-to-East line as well (squared 0.25, 0.11 to 0.48). That is a
  share of a short line, 0.15 in spreads against the calls' 1.29, and not
  the calls' direction: on the calls' own axes the gaps carry 0.06, −0.01
  and 0.00 of West-or-East, the interior's direction and the coast's
  (audit). What the gaps lack is the gain: no second dial for the interior
  West, and a third of the calls' gain across six regions.
- **The better control, run by the audit.** Sounds with no crow in them,
  from 1,386 of the same recordings (860 recordists), guess the region
  18.7% through one dial and 19.3% through five. Their own crow calls go
  from 36.8% to 46.1%, a difference in gains of 8.7 points (3.6 to 13.5).
  On the calls' axes they carry 0.18 of West-or-East where the calls carry
  0.85, 0.06 of the interior's direction against 0.25, and 0.15 of the
  coast's against 0.79. With 117 interior recordings the three-class
  contest on them has too little power to settle the second dial.
- Whether the coast's own dial is roughness. The coast is the roughest
  voice on the map and the furthest off this line, and both break at the
  same place, the Columbia: 0345 found the roughness stepping there, and
  the audit found the distance off the line doing the same. Whether either
  is the former Northwestern Crow is not tested.
- What any dial sounds like. Nobody listened.

My guesses: one dial 33% (40.6%), two 42% (44.0%), five 50% (51.7%), every
direction 52% (52.4%), the quiet gaps 25% and flat (22.5% rising to 26.0%).
Three classes 70% and 73% (66.8% and 71.3%). The interior West 0.55 along
(0.41) and 0.3 off (0.34). I expected it to be only weakly its own, and by
the bars set beforehand it is its own.

## What changed

- **One dial is the wrong picture of the West.** The Model layer shows the
  Northwest coast as the most western place and the interior West as partly
  western. Both are something else as well: the interior West everywhere,
  the coast from the Columbia north. That is Ben's "French is 70% Spanish",
  and it was right.
- **The way to break it down is a layer per region**, and at Ben's word the
  same day the Accents page has three: California, Interior West and
  Northwest coast, on a second row under the Model pill, beside the West or
  East dial. `regionchances.py` keeps each recording's six chances for the
  page's builder, and `map.json` has them by hexagon.
- **Inside the East this adds little a map can show.** The three eastern
  regions are told apart better with more dials and are still nearly one
  point.
- **"What does the fingerprint hear" has three things to name, not one**,
  and the coast's is the largest.

## What the audit changed

- **The page says the coast is two things.** It prints Washington's 1.13,
  British Columbia and Alaska's 1.01 and Oregon's 0.36 in place of the one
  average, and that the model takes Oregon's coast for California as
  readily as for the coast.
- **The page's three layers no longer borrow from 300 km.** California and
  the Interior West take 150 km and the Northwest coast 75 km, the distance
  at which the audit guessed an unheard recordist best
  (`promo/tools/build_accents.py` reads them from `audit/maps.json`). The
  West-or-East layer keeps its 300 km, which 0621 chose the same way.
- **The page states the interior layer is faint** and does not stretch the
  scale, and says "a third" is between a quarter and nearly half by space.
- **The page's second-pass paragraph is the audit's four checks**: its own
  rebuild, the planted blend, the no-crow sounds, and the layers with the
  place held out. It no longer says this part is unchecked.
- **My reading of the leanings table is withdrawn** (above), and so is what
  I told Ben from it: the interior West is not some western crows and some
  eastern ones.
- Left alone: the three-class gain of 2.9 with 5° blocks is under the
  plan's bar. The page makes no claim from that contest; it rests on the
  distances.

## Running it

With `crowgpt/.venv`, at low priority and eight threads: `dialscheck.py`
(made-up recordings, nine checks), `run.py` (a minute and a half),
`regionmaps.py <out.png>` for the picture and `map.json`. `regionchances.py`
is imported by both the picture and `promo/tools/build_accents.py`.
