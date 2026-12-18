# 0519 · Equal weight for two singers

The four microphone rule matched **345 of 348** unanimous
choices on 384 selected zebra finch segments. With each
bird weighted equally it reached **99.1%** agreement on
**91.2%** of the examples. The lowest pair score was
94.4%. Sensor level alone got 98.5% across birds and
answered every question.

[Selection and tests](PLAN.md) · [All counts](results.json) · [Related longer recordings](../0518-heard-across-the-room/README.md)

### One ten-second window per bird

Select the densest ten seconds for each of 20 sensors in
ten pairs using only the clean annotations, member lengths
and a list of ten earlier recording names to exclude.
Keep a quarter-second margin with 1 ms tolerance. Take
only that sensor's marks. Score at 24,414 Hz as in 0518
using the first four room microphones. Some of the same
birds were heard in 0516–0518. These are other files.

Each entry gives matches / unanimous choices / segments.

| Pair | Channel 0 | Channel 1 |
|---|---:|---:|
| 1 | 6 / 6 / 13 | 16 / 16 / 21 |
| 2 | 8 / 9 / 27 | 19 / 19 / 21 |
| 3 | 7 / 7 / 7 | 12 / 12 / 13 |
| 4 | 19 / 19 / 19 | 27 / 29 / 31 |
| 5 | 8 / 8 / 8 | 10 / 10 / 10 |
| 6 | 28 / 28 / 28 | 30 / 30 / 30 |
| 7 | 20 / 20 / 20 | 13 / 13 / 14 |
| 8 | 23 / 23 / 23 | 16 / 16 / 16 |
| 9 | 10 / 10 / 10 | 36 / 36 / 36 |
| 10 | 8 / 8 / 8 | 29 / 29 / 29 |

Averaging the four correlations per sensor, requiring
an answer every time, gave 97.8%. The same comparison
with the room off by one second gave 42.7%. With that
shift the unanimous rule matched only 44 of 191 choices.
Repeats and different noise properties can systematically
favor one side when nothing matches the room.

Taking the first *n* marks per bird, where *n* is the
smaller number available in each pair, gave 260 matches
on 261 unanimous choices from 288 marks. Equal weighting
then gave 99.3% on 92.1%. All three planned targets passed
on both versions. Some birds had few votes, including
the weaker sensor in pair two. Long bouts of similar song,
heavy selection for clean segments and use of both
transmitter and microphone in annotation all favor a high
score. No result here estimates performance for untagged
animals or the proportion of all calls that were marked.

Run `python pick_windows.py` with NumPy, SciPy, soundfile
and the private file indices, annotations and exclusion
lists. Run `python run.py` using the resulting manifest
and checked interleaved signed 16-bit excerpts under the
matching local experiment folder. All 20 were available.

**What changed.** The simple louder-sensor baseline holds
up even when both birds get the same weight. Keep the
microphone comparison as a second opinion where levels
are suspect. The hardest case here is a sensor that was
already weak on different material.
