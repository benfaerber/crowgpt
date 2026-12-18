# 0394 · Do two birds change pace together?

**The four-period score transfers from whale sequences to one flock
of eight zebra finches.** It is positive on all four dates. The
advantage of matching periods in time is 61 ms, compared with 14 ms
when each bird's rhythm is shifted independently. The two rook
colonies have very few usable triples and do not replicate this
result at the same settings.

[Plan](PLAN.md) · [Results](results.json) · [Prior pair ranking](../0342-other-flocks/) · [Whale method](../0390-phase-errors/)

## A different test from counting nearby calls

Take a call by each of two birds, beginning at most 500 ms apart.
Each must have a preceding and following call by the same bird
0.2 to 4 seconds away, appropriate to the faster calling rates here.
Look at each bird's two inter-onset intervals. Compute the mean
absolute mismatch across birds in chronological order. Subtract
this from the mismatch when the two intervals of one bird trade
places. If both birds call at a constant pace the gain is zero.
Intervals can repeat across comparisons. We checked sample sizes
at several scales before specifying one. The end times in the
finch table are placeholders. We only use the starts.

| Day | Comparisons | Gain | Rotated mean | Mates | Nonmates |
|---|---:|---:|---:|---:|---:|
| 1 | 2,041 | 78 ms | 23 ms | 66 ms | 81 ms |
| 7 | 1,162 | 13 | 7 | 46 | −5 |
| 11 | 723 | 79 | 4 | 118 | 33 |
| 18 | 130 | 75 | 22 | 127 | 30 |

Apply 0390's cyclic rotations to whole trains, preserving first and
last times and every period in each train. Redo the sampling for
each draw. Average over comparisons on each date then equally over
dates. Just one of 9,999 rotations matched the result (plus-one
p = .0002). The central 95% of rotations spans −11 to +38 ms.
Two dates by themselves do little better than this reference.
Omitting any date gives +56 to +78 ms. All four dates are the same
flock, too few dates for a one-sided date sign test at .05. Across
all comparisons changes are in the same direction just 53.4% of
the time. The sizes of changes carry much of the gain.

## Is it a signature of being partners?

Later, the four known pairs give the highest mean gain of the 24
possible male–female matchings (80 ms versus 17 ms on average).
That rank is unchanged after subtracting each link's average rotated
score. Every possible link has observations. On day one the later
partners give 53 ms versus 72 ms across all assignments. Eleven
arrangements do at least as well. Pair formation was under way
during the study. It is unsafe to assume any particular change date.
This exploratory comparison does not test a new flock, and [0342](../0342-other-flocks/)
already showed that counting close calls on those days ranks mates.

## Limits of transfer

With the original 2–8 s periods and one-second anchors the finches
give +153 ms in only 200 comparisons. For the individually labeled
rook calls the primary bird rule yields −23 ms in 33 comparisons
in the larger colony and −222 ms in only five in the smaller.
Widening the anchor to one second gives +65 ms and +309 ms. The
whale thresholds give three cases across both colonies. Many calls
inside rook choruses lack individual onset labels. The sign reversal
and tiny samples preclude a claim for rooks.

Run `run.py` with the inputs for 0340 and 0342. The script doubles
the microsecond times for the half-second comparison to use the
tested one-second rotation code, then divides the gains back by two.

**What changed.** Carry the bird comparison to independent groups
and to playback controls. Being able to follow a common cue or a
recording could explain the result without reciprocal exchange.
