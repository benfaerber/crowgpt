# 0401 · Replay the same sequence, lose the second response

**All 15 replays could be traced to the right bird and recording
by onset times alone.** We matched 109,750 detected playback starts
to their originals. With only those stimuli retained, the weaker
direction of response was stronger in **all eight original live
sessions** than in corresponding replays.

[Plan](PLAN.md) · [Clock fits and results](results.json)
· [Which side listens?](../0397-which-side-listens/)
· [Independent recount](../0400-which-way/)

## First verify the source

The study's key maps each recorded sequence to one side of an
earlier session. Rank all 28 possible sides in live sessions 27–40,
using just the designated playback stream and the candidate stream.
Compare all starts within ±15 s on matching days. In each 20-minute
block find the 120 ms range of offsets with the most support. Sum
counts above a flat lag expectation and divide by the geometric
mean of onset counts. The highest score always agreed with the key.

Playback clocks drift by several seconds. For each day separately
estimate a line through local peaks with a robust slope and median
intercept, then refit while narrowing the tolerance. Keep mutually
nearest starts. The nearest alternative uses its own fit. No
response timings, durations or sound features guide registration.

| Check | Matched detections of 111,207 playback starts |
|---|---:|
| Within 20 ms | 95,706 |
| Within 50 ms | **109,750** |
| Within 100 ms | 110,098 |
| Within 50 ms, fit on alternating blocks and score the others | 109,696 |
| Within 50 ms, strongest alternative source | 15,606 |

The 50 ms matches account for 98.7% of playback onsets and 96.3%
of corresponding source starts, counting a source again if it
was replayed twice. There were 53 potentially ambiguous matches
before the mutual-nearest requirement resolved alternatives.
Across individual replays the correlation of **durations**, omitted
from the match, ranged from .894 to .965. The alternate-block
check estimates a line on one parity of blocks with a 15 s guard,
scores the other and swaps. It still uses the known source key.

## Keep only the same initiating calls

Retain the matched initiator starts at their measured times, keeping
the other bird's complete series of starts. Re-run the 0397 rule in
each direction after the two-second quiet requirement. Equal
replay-session means are in percentage points above local baselines.

| Setting | Original partner or new listener | Initiating side | Weaker per session |
|---|---:|---:|---:|
| Original pair | 19.74 | 15.34 | 11.09 |
| One side replayed | 12.02 | 0.22 | 0.22 |
| Replay, potential leakage removed | 9.50 | −0.08 | −0.09 |

The middle row picked the right listener in 15/15 sessions. In
the last row, project every start of the original **other** bird
into the playback clock. Drop all 5,964 new listener starts within
100 ms of one of these, including any real replies with similar
timing. This leaves 14/15 correct. Session 3014 reverses by just
0.13 percentage points. The original audio alone cannot tell us
which detections were leaks.

Average the difference in weaker directions within source session
before comparing the eight originals. Mean advantage of live pairs
**9.83 percentage points**, or 10.08 after the conservative deletion.
Both comparisons were positive in all eight (one-sided sign flips
p = .0039). Birds recur across sources. The original and replay
listeners generally differ. Two replays used the original partner.
A fall in the recording's responsiveness is expected by design.
This comparison checks the direction measure against a known change
in the opportunity for interaction.

Run `run.py` in the 0396 environment after 0400. The saved arrays
map each retained stimulus to the corresponding calls in both
tables. The tests use artificial drifts, missing events, extra
detections, ambiguous neighbors and time limits.

**What changed.** Matched stimuli make it possible to test the
repeatability of responses to individual calls, separate from the
general tendency to answer. The shared schedule provides a stronger
control than averaging over unrelated playbacks.
