# 0406 · Some birds heard the same schedule at twice the speed

We reconstructed time slots for random-interval playback from
**other birds' recordings**. On four 1 s grids, using only donors
on 0.5 s grids and other live subjects, **17,199 of 17,321**
playback detections in the scored regions were predicted within
80 ms. There were also 17,321 predictions. This is 99.3% agreement
in both directions after rescaling. Matching timing does not tell
us which sounds filled the slots.

[Plan](PLAN.md) · [Reconstruction choices](inference.md) ·
[Results](results.json) · [Cross-speed check](speed.json)

## A source of independent timing information

The random-interval treatment contains brief, nearly regular
opportunities to play a sound, most left empty. There are long
runs of matching occupied slots across different recordings. Some
slower or sparser schedules share subsequences. Random intervals
within a presentation can coexist with a repeated schedule across
presentations. The recording clocks also drift by a few tens of
parts per million.

Use the 0396 split into continuous segments and playback channels.
Infer runs and approximate occupancy groups from the playback
patterns. Hold out alternating 90 s blocks and keep 4 s clear at
each edge. Recover the local clock's rate and phase and match each
donor run to the calibration slots. At every target position take
one vote per other session, excluding the same listener and
weighting votes by the fourth power of the calibration F1 score.
Now compare predictions on the withheld slots to the detections
there. Reverse the split and repeat.

The run boundaries and groups were inferred using the complete
playback sequences. This is a check of the **local** reconstruction
given that structure. The [cross-speed check](speed.py) was added
after seeing the initial results to isolate the scaling effect.

| Sessions | Subjects passing | Detections, total | In scored slots | Predicted | Matched at 80 ms |
|---|---:|---:|---:|---:|---:|
| All 16 | 10 of 12 | 111,139 | 95,066 | 94,005 | 91,734 |
| 13 meeting both 90% criteria | 10 | 95,018 | 83,703 | 83,796 | 81,735 |
| 3 below threshold | — | 16,121 | 11,363 | 10,209 | 9,999 |

Across all 16 recordings, 90,606 matches are within 20 ms.
The 13 qualifying sessions cover 973,597 slots including predicted
silences. In 2003 the detected playback rate is about 5%, but its
subset of the common schedule differs from those of the other
5% sessions. Only 35 detections could be scored, 14 correctly.
There is no exact-rate donor for 2010. Recovery there was 89.2%
and for 2016 it was 86.5%.

## Use

After 0396, run `run.py` followed by `speed.py` in the same Python
environment. The local schedule arrays retain **both fits** per
time region. Use only rows marked `score` with positive `support`
for analysis. Keep the time segment, piece and guards. Never
treat the two reconstructions of one clock as extra trials.
A [test](test_presentation.py) deletes all held-out starts in a
simulated target and checks that the predicted times and slot
assignments stay identical.

**What changed.** The reconstruction provides plausible occupied
and silent slots even when one detector might miss a sound near
a response. It also means many birds shared timing. Count birds,
show schedule reuse and avoid treating slots as independent
experiments. These are estimated exposures. Only playback logs
or an independent audio track could verify actual presentation.
