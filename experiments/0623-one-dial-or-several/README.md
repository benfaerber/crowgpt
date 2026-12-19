# 0623 · Is place one dial or several?

**Several: three dials carry nearly all of it. And the interior West is not
a blend of California and the East.** It sits 0.41 of the way from the East
to California and a third of that distance off the line between them, and a
second dial tells it from everything else far better than one does (0.74 to
0.84). The Pacific Northwest coast is further off still. The Model layer on
the Accents page calls it 93% western; it is as western as California along
that one line and nearly a whole California-to-East distance away from it
sideways.

[Plan](PLAN.md) · [Results](results.json) · [Per-hexagon chances](map.json)

Ben, looking at the Model layer: it reads as a continuum, and one dial would
call French 70% Spanish. Is there a way to break it down further?

Not audited: one session wrote and ran this.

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
(2.0 to 4.8). The third adds the most. After three there is little left,
and by distance the first three hold 76%, 16% and 7% of what separates the
regions.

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
that neither end has.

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

The interior's 77% on the map is mostly not recordists who each sound 77%
western. Six in ten sound western outright and one in six eastern. A
recordist's average is a few recordings, so the middle column is wider than
the truth for all three.

## The picture

`regionmaps.py` draws the chance of each region on the page's hexagons, and
`map.json` keeps the numbers. California, the interior West and the
Northwest coast each light their own ground. Midwest, South and Northeast
are three shades of one East, with the South strongest along the Gulf and
the Northeast in the Maritimes. These come from models that never heard the
recordist, not the place: California is its own region, so there is no
leaving it out and still asking for it.

## What this does not show

- **What the dials are.** A dial is a direction in 1,024 numbers along
  which regions differ. Breaking the map down by region gives each layer the
  name of a place, not of a sound.
- **How many accents there are.** Six regions can show five dials at most,
  and the regions are lines I drew. Three is how many these six need.
- **That none of it is the place.** The quiet gaps guess the region 26% of
  the time, and in their own distances the interior West is off the
  California-to-East line as well (squared 0.25, 0.11 to 0.48). What the
  gaps lack is the gain: no second dial for the interior West, and a third
  of the calls' gain across six regions. The audit's better control, other
  loud sounds from the same recordings, was not run here.
- Whether the coast's own dial is roughness. The coast is the roughest
  voice on the map and the furthest off this line. Nothing here connects
  the two.

My guesses: one dial 33% (40.6%), two 42% (44.0%), five 50% (51.7%), every
direction 52% (52.4%), the quiet gaps 25% and flat (22.5% rising to 26.0%).
Three classes 70% and 73% (66.8% and 71.3%). The interior West 0.55 along
(0.41) and 0.3 off (0.34). I expected it to be only weakly its own, and by
the bars set beforehand it is its own.

## What changed

- **One dial is the wrong picture of the West.** The Model layer shows the
  Northwest coast as the most western place and the interior West as partly
  western. Both are something else as well. That is Ben's "French is 70%
  Spanish", and it was right.
- **The way to break it down is a layer per region**, and at Ben's word the
  same day the Accents page has three: California, Interior West and
  Northwest coast, on a second row under the Model pill, beside the West or
  East dial. `regionchances.py` keeps each recording's six chances for the
  page's builder, and `map.json` has them by hexagon. The page says this
  part has had no second pass; an audit of this experiment was started when
  the layers were built.
- **Inside the East this adds little a map can show.** The three eastern
  regions are told apart better with more dials and are still nearly one
  point.
- **"What does the fingerprint hear" has three things to name, not one**,
  and the coast's is the largest.

## Running it

With `crowgpt/.venv`, at low priority and eight threads: `dialscheck.py`
(made-up recordings, nine checks), `run.py` (a minute and a half),
`regionmaps.py <out.png>` for the picture and `map.json`. `regionchances.py`
is imported by both the picture and `promo/tools/build_accents.py`.
