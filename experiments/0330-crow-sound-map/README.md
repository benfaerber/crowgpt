# 0330 · A map of how crows sound in different places

**A page you can click and listen to, not a new test.** It draws the calls
measured in [0326](../0326-do-neighbours-sound-alike/README.md) as 225 hexagons
across North America: 8,759 American Crow recordings by 3,061 people. Pick
pitch, raspiness, length or time between calls, then click a place to hear it.

Open `data/experiments/0330-crow-sound-map/crow-sound-map.html`. It is one
file, needs no server, and holds corpus audio, so it stays out of the tree.

| Region | People | Pitch |
|---|---:|---:|
| Pacific Northwest | 315 | 659 Hz |
| California | 325 | 611 Hz |
| Interior West | 340 | 612 Hz |
| Midwest | 402 | 655 Hz |
| South | 764 | 654 Hz |
| Northeast | 1,192 | 651 Hz |

## How the colours are made

Season, hour, file format, noise and signal level are removed as in 0326. Each
person counts once per hexagon, and a hexagon needs three people. Averages are
then pulled toward the overall one by as much as the number of people calls
for, so one odd recordist cannot paint a place. All four views share one scale,
in units of how much people differ within a place, so a pale map means little
difference between places.

| View | Variation lying between hexagons | Expected by chance |
|---|---:|---:|
| Raspiness | 19.7% | 6.3% |
| Pitch | 15.5% | 6.3% |
| Length | 11.4% | 6.3% |
| Time between calls | 9.6% | 7.0% |

All four are beyond chance at p = 0.0005, the smallest 2,000 shuffles can give.
That shuffle is looser than 0326's tests: people in one hexagon may have
recorded the same birds. 0326 found no regional pattern in the time between
calls and none in length in its development half, and its answer is the one to
use.

## Limits

- Only the gap between the West and the East was tested and audited. Low
  patches in south Florida and eastern Canada were seen here first, and are not
  findings.
- The clips marked as close to the average were picked for that, so they make
  places sound more distinct than they are. Random ones sit beside them.
- Nobody has listened to all 1,200 or so clips. Each has a call BirdNET names
  American Crow at 0.5 or more.

## Running it again

`crowgpt/.venv/bin/python experiments/0330-crow-sound-map/run.py`, about a
minute. `chance.py` prints the table above. Both need 0326's data folder and the outlines in
`data/research/map-outlines/`.

## What changed

Nothing in the models. The regional pitch gap can now be heard, and south
Florida and eastern Canada are places to look at if regional voices are tested
again.
