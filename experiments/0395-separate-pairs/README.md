# 0395 · The shared pace result misses in short recordings of pairs

**No replication here.** Two of seven eligible pairs have a positive
score, three negative and two tied. The mean gain is 12 ms versus
10 ms under independent rotations of each bird's calling rhythm.
There are only 44 usable comparisons from 1,631 marked segments.

[Plan](PLAN.md) · [Results](results.json) · [Original finch comparison](../0394-two-bird-clocks/)

## What counted once

Two seven-minute recordings include three views of the same events.
Take only confident on-bird marks, converting 1-based samples at
24,414 Hz. A second dataset joins eight 15 s excerpts end to end.
The written summary instead gives 77.71 s and 463 annotations. The
supplied pair index spans 120 s and the actual table contains 721
rows, with the last ending at 118.51 s. We used the index and split
before forming any call sequences. One row lacks finite times.
Keep the proper on-bird channel for each individual. The label for
unclear boundaries often identifies overlap. Retain such marks
but exclude suspected crosstalk, orphans and uncertain labels.
One individual recurs across the two datasets. Omit that short clip.
These records include units as small as parts of song.

| Recording | Kept segments | Eligible | Gain |
|---|---:|---:|---:|
| Long 1 | 506 | 17 | +81 ms |
| Long 2 | 560 | 6 | −119 ms |
| Short 1 | 49 | 0 | — |
| Short 2 | 85 | 3 | 0 |
| Short 3 | 28 | 6 | +268 ms |
| Short 4 | 140 | 0 | — |
| Short 5 | 134 | 4 | −4 ms |
| Short 6 | 74 | 4 | −141 ms |
| Short 7, repeated individual | 59 | 0 | — |
| Short 8 | 55 | 4 | 0 |

Each comparison uses periods 0.2–4 seconds on either side of two
starts within half a second. Apply [0390](../0390-phase-errors/)'s
signed gain. Each available pair has equal weight. Pair resampling
gives a 95% interval of −74 to +109 ms. Exact one-sided pair sign
p = .438. Rotating the periods and recomputing the entire sample
9,999 times gives p = .485. On average 6.38 pairs and 28 comparisons
qualify after rotation. The number of nearby starts is a different
question from whether changes of pace line up.

With consolidated long-file times and additional mic-only marks in
the short files the gain is +5 ms on 57 comparisons. Excluding
approximate boundaries leaves only two pairs, −19 ms. Merging
segments across gaps under 100 ms produces −45 ms over 69 cases.
Changing to 24,414.0625 Hz gives the same rounded main result. The
extra clip has no qualifying main cases.

Run `run.py` after 0394 with the local tables and annotation zip.

**What changed.** Keep the result in the original flock separate.
The next test needs sustained interactions, a larger sample of birds,
and controls where only one animal can adjust its pace.
