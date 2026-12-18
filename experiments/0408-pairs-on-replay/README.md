# 0408 · Late answers to two calls in natural sequences

After a second call, the listener started a call in the 250–800 ms
window in **17.15%** of comparisons. Two isolated calls and a
pooled baseline predict 15.10%. This **+2.05 point** difference
passes the stated test, but falls to **+0.33 points** using a
separate baseline for each comparison. This is fragile evidence.

[Plan](PLAN.md) · [Results](results.json) · [Random intervals](../0407-the-second-call/)
· [Clock alignment](../0401-replay-clocks/)

## A new playback condition

Use 13 presentations to new listeners, seven original recordings
and nine recipients. Place the original caller's starts on the
replay clock using the fitted daily maps. Neither the original
partner's responses nor the new listener's starts determine which
pairs to compare. After 2 s without an onset by this caller, take
pairs 400–600 ms apart, followed by at least 800 ms without
another start by the caller. Isolated calls have no further start
by this caller for 1.4 s. Keep full coverage on both recordings.

There were 1,644 such pairs and 31,978 isolated calls. For 1,630
pairs, at least five isolated calls occurred in the same day and
half hour. For each pair compare the reply after the second sound
to the reply after an isolated sound, plus the residual rate after
a single sound followed by the pair's exact delay, minus the
baseline. Use a pre-call window ending 200 ms before each first
sound and average the three baseline estimates. Give pairs equal
weight in a replay, replays equal weight in an original and each
original equal weight.

| Window after second slot | Both sounds | First only | Second only | Baseline | Excess, points |
|---|---:|---:|---:|---:|---:|
| 250–800 ms | 17.15% | 9.65% | 14.87% | 9.42% | +2.05 |
| 100–800 ms | 22.05% | 12.15% | 22.80% | 11.57% | −1.32 |
| 100 to under 250 ms | 6.99% | 2.85% | 8.78% | 2.52% | −2.10 |
| 300 to under 500 ms | 7.73% | 3.58% | 6.55% | 3.39% | +1.00 |
| 500–800 ms | 7.93% | 5.30% | 5.52% | 5.12% | +2.23 |

Each window scores any listener start, so these rates need not
add. The late comparison is positive in six of seven originals
(one-sided sign-flip p = .023) and eight of nine new listeners
(+2.85 points, p = .029). With neither replay listener nor original
session repeated it gives +2.82 points (five of seven, p = .055).

## The baseline matters

Listeners were already calling more before pairs (10.28%) than
before the isolated sounds (8.99%). Subtract the corresponding
pre-call rate separately for each category. The estimated advantage
falls to +0.33 points (p = .375). In session 3022, for example, the
32 pairs have a 37.5% pre-call rate against 19.5% for singles.
Baseline uncertainty is substantial with this amount of data.

Requiring aligned local detections gives +2.98 points. Removing
new listener detections within 100 ms of the projected original
partner's starts gives +1.53, requiring matched durations gives
+1.84 and using ten-minute blocks gives +2.86. These checks reuse
the same observations. Each of them retains the pooled baseline.

Run `run.py` in the 0396 environment after 0401. The test borrows
the window from a secondary result on another playback condition.
The two assessments share some birds and are subject to common
detection errors.

**What changed.** Examine whether answers move later in the
window. The total chance of a response shows no consistent
increment beyond the two isolated effects, and the later-window
advantage depends on how one controls for prior activity.
