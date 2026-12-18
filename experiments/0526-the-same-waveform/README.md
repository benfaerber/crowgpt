# 0526 · Exactly the same sound across two tables

In **144/144** sampled main calls with another bird
marked for at least 20 ms, the corresponding sound
is identical in **all five microphones** in the two
tables. This is a sample check of [0524](../0524-whose-voice-overlaps/).
For a second, complementary check, both named animals'
vibration channels are stronger than any other in
**2,205/2,463** shared intervals. This check fails
badly in the smallest overlap group.

[Plan](PLAN.md) · [Results](results.json) · [Code](same_sound.py)

### The clocks agree

Use the [0525](../0525-groups-without-tags/) sample,
selecting the longest collision per main call with the
event ID as tie breaker. Take the difference in onset
seconds times 24,414 Hz, rounded. Compare every shared
sample of the **recordings**, including margins, with
no interpolation, tolerances or normalization.

| Group | Recordings | One sample early | Exact offset | One sample late |
|---|---:|---:|---:|---:|
| A | 44 | 4 | 51 | 7 |
| B | 44 | 9 | 58 | 10 |
| C | 5 | 1 | 4 | 0 |

At one more sample than the correct shift there are
zero matches. Replacing the main clip by a similarly
long one from a different file also gives zero. No
match needs more than a sample of adjustment. Even a
perfect sound match can contain a single audible bird.

### Do the tags also support two callers?

Use the companion clip for **all** 2,576 links found in
0524. Drop 113 with a third bird marked during the
intersection. This leaves 2,007 main events from 247
recordings. An event can contribute several times. Take
RMS in 700–3,200 Hz during the intersection. Separately
use mean peak absolute correlation with the four wall
microphones over ±5 ms. In each column both named
channels have to outrank all remaining channels.

| Group or duration | Links | RMS | Correlation |
|---|---:|---:|---:|
| A | 1,292 | 1,104 | 823 |
| B | 1,155 | 1,099 | 942 |
| C | 16 | 2 | 1 |
| 20 to under 50 ms | 743 | 671 | 417 |
| ≥50 ms | 1,720 | 1,534 | 1,349 |

In 891 links the same companion clip has another
≥20 ms interval marked only for the companion bird.
Compare the longer qualifying flank to the shared
interval. The main bird beats the remaining candidates
on RMS in **811** shared intervals and **476** flanks.
For the companion bird the corresponding counts are
803 and 806. Both win together in 781 and 472.
The weaker of the two divided by the strongest rival
has median 4.26 during shared time and 1.05 outside.

Body vibrations informed the original labels.
Crosstalk, sensor quality and ordering can affect the
comparison. In particular, the correspondence of tag
channels to bird indices in C needs checking. Of the
144 sample links, 142 survive the third-bird exclusion
and 128 pass the RMS comparison. Run `python run.py`
after 0525 to regenerate these checks.

**What changed.** The time conflicts are present in
the recorded signals. A random split by event across
both tables can reuse exactly the same audio. Split
by recording, and retain the separate question of how
many birds were audible to an airborne microphone.
