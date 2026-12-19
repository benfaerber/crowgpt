# 0621 · Does BirdNET's fingerprint draw a better map than pitch?

**Yes. It is not only a guesser.** Draw the map from half the recordists and
again from the other half: for pitch the two agree 0.50, for the fingerprint
0.90. With each side's average taken off, so that West against East cannot
help, pitch agrees 0.39 and the fingerprint 0.61 (95% interval 0.54 to 0.67),
and the fingerprint holds a second map there (0.51) that one number has no
room for. Neighbouring hexagons agree, a stranger's calls redraw the map of
where they came from, and the background they were mixed into adds nothing.

[Plan](PLAN.md) · [Results](results.json) · [The map](map.json)

Ben asked whether the fingerprint can improve the map or only guess a region
for a new recording. 0349 showed the guessing.

Not audited: one session wrote and ran this, on the cache 0349 used. 0349
itself has since been audited and stands.

## How well each map repeats

8,759 recordings folded into 3,829 voices (one person's recordings in one
105 km hexagon). 200 random halves of the 3,061 recordists. Agreement is the
correlation, over hexagons with four or more voices in each half, between one
half's map and the other's. For a view with several numbers the direction to
map is found in the first half alone and the second half is read along it.

| | Hexagons | Pitch | Seven measures | Fingerprint | Quiet gaps |
|---|---:|---:|---:|---:|---:|
| The continent | 106 | 0.50 (0.41–0.58) | 0.45 | **0.90** (0.82–0.94) | 0.42 |
| Each side's average taken off | 106 | 0.39 (0.28–0.49) | 0.28 | **0.61** (0.54–0.67) | 0.17 |
| East alone | 82 | 0.43 | 0.29 | 0.66 (0.57–0.73) | 0.18 |
| West alone | 18 | −0.09 (−0.35–0.14) | 0.26 | 0.80 (0.74–0.87) | 0.16 |

Inside a side the fingerprint beats pitch by 0.22 (0.12 to 0.31). The plan's
three conditions are met.

The fingerprint's second and third directions repeat too: 0.66 and 0.61
across the continent, 0.51 and 0.32 inside a side. The seven measures' best
direction is no better than pitch alone.

Inside the West pitch draws nothing, which is what 0348's state table said,
and the fingerprint draws something. That row is 18 hexagons, and voices
dealt among them at random reach 0.65 by luck.

## Is it the place or the calls?

| Inside a side, first direction | Pitch | Fingerprint |
|---|---:|---:|
| Voices dealt among hexagons of their side | 0.00 (−0.19–0.24) | 0.00 (−0.20–0.17) |
| Neighbours: one half here against the other half next door | 0.52 (0.42–0.62) | 0.66 (0.60–0.71) |
| What the host's background added to a stranger's calls, mapped here | 0.01 (−0.10–0.12) | 0.05 (−0.03–0.12) |
| A stranger's calls, mapped where the stranger was | 0.40 (0.29–0.50) | 0.61 (0.54–0.67) |

Across the continent the last two rows are 0.03 (−0.08–0.14) and 0.91 for
the fingerprint. Twins laid where their donors were recorded redraw the map
as well as real calls do, and what the host's background added redraws
nothing.

One exception. Along the fingerprint's second direction inside a side, what
the background added agrees with the map at 0.06 (0.01 to 0.10). The calls
carry 0.48 along the same direction. It is a trace, and it is there.

BirdNET's view of the quiet gaps makes a map of its own that repeats at 0.42
across the continent and 0.17 inside a side. I guessed 0.6 or more. The
background is a worse map than the voice.

## What the maps look like

Not tests. From `map.json`, the 128 hexagons with eight or more voices, all
recordists together. `mappreview.py <out.png>` draws them.

- **The first map is the Pacific coast against everything else.** The
  Northwest coast is at the far end of it (2.0 on a scale where the East
  averages −0.3), California next, the interior West in between (the West
  averages 0.65). It agrees with 0349's "how western does it sound" at 0.87
  and with pitch not at all (−0.07). Pitch puts California low and the
  Northwest coast high, at opposite ends. The fingerprint puts them at the
  same end.
- **Inside a side, the first map is the pitch map's pieces again.** The far
  Northeast and Florida on one end, the Appalachians and the interior
  Southeast on the other. It agrees with pitch inside a side at 0.53 and
  repeats at 0.61 where pitch repeats at 0.39.
- **Inside a side, the second map runs south to north** (0.52 with how far
  north a hexagon is): Florida, the Texas coast and southern California at
  one end, the prairies at the other. Pitch does not show it. It is the
  direction with the trace of background.

## The layer on the Accents page

Ben asked for this on the Accents page the same day. What went on is the one
pattern with a name: how western a place sounds. `western.py` gives every
recording the chance of West from 0349's model, each state scored by a model
that heard no recording made there and nobody who recorded there. Scored
that way it is right 83.5% of the time (81.9 to 84.9), the figure 0349's
`doubts.py` got. The Northwest coast is in none of the lessons, and 95.5% of
its 704 recordings are called western.

The page smooths that chance over 300 km, as it does pitch. Guessing each
recordist's voices from everyone else's map, 150 and 300 km are equally good
(`western.json`), so the layer borrows no further than the pitch layer does.

It is the layer and not the first direction above because a chance of West
can be captioned and "direction 1" cannot. The two agree at 0.87 across
hexagons. The split-half figures in this README are for the directions, and
the page says so.

## What this does and does not show

It shows that there is a map in the fingerprint, about twice as repeatable
as the one pitch draws, that most of it is inside the two sides, and that it
belongs to the calls.

It does not draw a border. Whether hexagons fall into pieces with edges is
0344's question and its method, on these directions instead of pitch.

It does not say what the directions are. A map of "the first direction"
cannot be captioned. A south-to-north pattern in particular could be the
time of year, or northern birds that winter in the south, with conditions
taken off only by a straight line.

The intervals resample hexagons as if each stood alone. Neighbours do not,
so for anything regional they are too narrow. The dealt row is the honest
zero.

My guesses: pitch 0.4 to 0.5 across the continent (0.50) and the fingerprint
0.8 (0.90); inside a side pitch 0.2 (0.39) and the fingerprint 0.5 (0.61);
background added zero (it was); the quiet gaps 0.6 or more (0.42).

## What changed

- **The answer to Ben's question is both.** The fingerprint guesses a region
  for a new recording (0349) and it draws a better map of the ones we have.
- **The Accents page has a third layer, Model**, and a section saying what
  it is. It shows the chance of West, which has a name. The patterns inside a
  side are not on the page: they wait for borders by 0344's method and for a
  name each, which is the "what does it hear" experiment in `FUTURE.txt`.
  The page says the split-half comparison has had no second pass.
- **The Northwest coast and California belong together in the fingerprint.**
  The site says the Northwest coast is the roughest voice and California the
  lowest, as two separate places. Both stay true. The first thing BirdNET
  hears is what they share.
- `map.json` is written for whoever draws it.

## Running it

With `crowgpt/.venv`, at low priority and eight threads: `redrawcheck.py`
(made-up hexagons, nine checks), `run.py` (six minutes), `run.py --map` to
rewrite `map.json` alone, `western.py` for the page's layer (half a minute
the first time).
