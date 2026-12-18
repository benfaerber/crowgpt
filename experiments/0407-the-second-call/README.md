# 0407 · Does a second call add as many answers?

At half-second spacing, a playback added **8.93 percentage points**
to the probability of a listener calling after an empty slot and
**10.71 points** after a sound. Each comparison was positive in
all nine birds. The difference between them, **+1.78 points**,
missed the two-point target (two-sided p = .113).

[Plan](PLAN.md) · [Scores](results.json) · [Recovered schedules](../0406-shared-schedules/)

## Count the four possibilities

Take two consecutive slots A and B. Keep 2 s clear before A and
800 ms clear after B on the reconstructed schedule. Both slots
can contain either a sound or a silence. Require coverage through
the whole window. Count any listener start 100–800 ms after B.
Use the 0406 predictions without conditioning on local playback
detections. In particular, a listener can answer A before B.

| A | B | Slot pairs | Listener called after B |
|---|---|---:|---:|
| Quiet | Quiet | 421,487 | 6.22% |
| Quiet | Sound | 37,317 | 15.15% |
| Sound | Quiet | 37,101 | 7.54% |
| Sound | Sound | 3,468 | 18.25% |

Each of 257 half-hour blocks has all four combinations. Within
a session weight blocks by the reciprocal of the sum of the four
reciprocal sample sizes. Then give each of nine recipients equal
weight. Some candidate pairs share slots and answers. The
sign-flip tests are across subjects conditional on the repeated
schedules. They cannot establish variation over new schedules.

## Is the effect of B different when A contained a sound?

Six of nine recipients have a positive difference. The advantage
is 1.01–2.25 points leaving one bird out. Before A it is +0.22
points. In the 400 ms before B it is −0.81 points. Restricting to
slots where the local detections agree gives +1.75. Including two
additional half-second sessions that missed the reconstruction
criterion gives +1.52. The advantage is +3.13 in the first half of
recordings and +0.43 in the last. For four qualifying one-second
presentations the difference is +0.49 points.

Counting all calls instead of just the first gives +1.88 calls per
100 opportunities. Comparing to independent chances of calling
above a common baseline gives +1.95 probability points.

| Alternative reply window after B | Difference, points | Two-sided p |
|---|---:|---:|
| 100 to under 300 ms | −0.92 | .277 |
| 300 to under 500 ms | +2.06 | .020 |
| 500 through 800 ms | +0.71 | .082 |
| 250 through 800 ms | +2.91 | .008 |

The later-window signal was one of many checks. In the last row
three birds contribute most of the gain. A delayed answer to the
first sound, an altered chance of being ready to respond, acoustic
masking or a missed detection could all influence these curves.
The original analysis window remains the primary result.

Run `run.py` after 0406 using the 0396 environment. The program
uses the held-out slot predictions even when a detection disagrees
and tests separate the local confirmation check from the main
assignment.

**What changed.** Use the four-way comparison to separate the
effect of a second signal from a continuing response to the first.
The timing of the difference is worth checking on another type
of presentation. There is insufficient support here for saying a
pair of sounds generally has a special effect.
