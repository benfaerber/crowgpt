# 0508 · A crow on two clocks

**One hour lines up.** Without using file identity, call
times or behavior annotations, microphone 8 selected
movement trace 13 from twenty candidates. Correlation was
.787 in the search minutes and **.818** in the other
minutes. In six successive ten-minute windows the best
offset varied by only **20 ms**. The IDs agreed when
checked. This confirms a clue in a prior local note.

[Plan](PLAN.md) · [All rankings and offsets](results.json)

## Search

Use the ten one-hour mono recordings on wild carrion
crows, nine at 46,875 Hz, one at 187,500 Hz. Use all
20 separate accelerometer files, 14,043,669 samples at
50 Hz across 11 birds (78.02 hours). Sort both sets of
names lexicographically and use one-based indices here.

* From the microphone, RMS in the 20–200 Hz band after
  a third-order Butterworth bandpass. From acceleration,
  vector magnitude after a two-pass second-order 1 Hz
  high-pass on each axis. Use 200 ms RMS frames, log
  transform and clip to the 1st–99th percentiles per
  series. Match changes in activity. No speech detector.
* For every file pair and every 200 ms shift with at
  least 20 minutes of overlap, calculate Pearson r on
  alternating minutes of sound. Fit both local means
  within each overlap. Keep one alignment per microphone.
  Apply the frozen shift to unused minutes. Also require
  support over both halves of the sound file.
* Require at least .55 in search minutes, a .15 lead
  over the second best movement file, .50 in unused
  minutes and .40 in each half computed on all minutes.
  Alternating minutes share longer periods of activity.
  One spurious alignment had .496 and .516 but only
  .009 lead. The winner had a .261 lead.

| Mic | Movement | Search | Next best | Other minutes |
|---|---|---:|---:|---:|
| 1 | 18 | .496 | .487 | .516 |
| 2 | 15 | .533 | .482 | .361 |
| 3 | 16 | .464 | .412 | .101 |
| 4 | 16 | .578 | .514 | .392 |
| 5 | 3 | .475 | .475 | .314 |
| 6 | 16 | .485 | .484 | .249 |
| 7 | 9 | .374 | .325 | .225 |
| **8** | **13** | **.787** | **.526** | **.818** |
| 9 | 6 | .362 | .323 | .122 |
| 10 | 5 | .399 | .283 | −.002 |

## A usable join

At the best 200 ms resolution offset (+.6 s) the two
halves gave .767 and .843. Refine on all the observations
with 20 ms bins up to two seconds either side. Sound
at time t corresponds to movement at **t + .54 s**.
For the six panels the optima were .54, .54, .54, .56,
.56 and .54 seconds, with correlations .571–.824.
This measures agreement of changes in activity. Filters,
mounting and the physical sources of motion and sound
can contribute latency.

The fine-scale correlation was .735. Shifting a minute
in either direction gave .234 and .238. The static
component of acceleration gave .148. Even **700–3,200
Hz** sound gave .770. A broad increase in energy can
reflect movement or movement noise. It is a poor proxy
for presence of a call here.

## What the annotations can tell us

After the join, six marked flight intervals totaled
180 s and two nest intervals totaled 45 s. All remaining
3,375 s had unknown behavior. All state transitions in
the 20 files are on a five-second grid. The study used
synchronized **audio** to label flight (wingbeats, sometimes
followed by wind) and nest proximity (chicks begging
without wingbeats). Using the presence of begging to
predict this nest label would be circular.

The sound files have 2,200 positive annotations over two
kinds of vocalization. The species column is missing.
In microphone 8, presumed adult crow, 98 of 100 positive
onsets and all ten uncertain onsets occur during unknown
behavior. Two are in flight. Neither source names a
caller for an individual event.

Run `python run.py` with NumPy, SciPy and SoundFile. The
movement directory is the unique local `clip_data` under
a dataset with 20 CSVs and a metadata file. Set
`CROW_MOVEMENT` to select it explicitly if needed. The
audio and marks are in the local research directory.
Cached 50 Hz data are in the ignored experiment folder.

**What changed.** There is one hour of usable simultaneous
sound and movement. Work directly with the three axes on
this hour. Do not transfer this clock to other recordings
or use sound-based behavior labels as independent outcomes.
