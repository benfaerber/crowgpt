# 0499 · The same sounds, different histories

**The responses identified which bird had which previous
rule in 14 of 15 comparisons.** The two listeners had
the same task on their respective test days. We compared
them on the same stimulus filenames, all unrewarded, all
on the first appearance of that name for each listener.
They had different assignments the day before. In **13
of 15** comparisons each bird separately waited more
often on its own previous target than on the other bird's.

[Plan](PLAN.md) · [Results](results.json) ·
[Trials](../0469-decisions-on-the-last-day/) ·
[Switches](../0471-yesterdays-rule/) ·
[Recover the calendar](../0477-the-erased-calendar/)

## One example

Listeners 4 and 5 were both learning to wait on begging.
On 25 shared Tet files, listener 4 waited 20 times and
listener 5 waited 11 times. On 25 shared aggression files,
listener 4 waited ten times and listener 5 waited 23.
That points to Tet for 4 and aggression for 5. Both are
correct. Mean advantage is ((20−11) + (23−10))/50 = .44.
A general tendency for one bird to wait or for one sound
to attract waits cancels in this comparison.

## All 15 including the miss

Each cell gives waits by A and B on a common denominator.
Use all 112 switches from 0471 on successive undisputed
dates. Choose two listeners with the same current task,
different previous targets and common first presentations
of **both** previous targets, accepted in 0469. The table
orients A and B by listener index. A correct prediction
means A had a stronger relative preference for A's old
category over B's than B did. The reported difference is
half that difference of preferences, in percentage points.

| A & B | Today | A's previous, A vs B | B's previous, A vs B | Difference |
|---|---|---|---|---:|
| 1 & 3 | Tu | Ag 6 vs 0 / 12 | LT 6 vs 14 / 14 | +53.6 |
| 1 & 11 | Tu | Ag 4 vs 6 / 6 | Be 2 vs 10 / 10 | +23.3 |
| 1 & 7 | LT | Be 21 vs 13 / 21 | Ag 8 vs 10 / 12 | +27.4 |
| 2 & 6 | Di | Ag 18 vs 14 / 19 | So 15 vs 18 / 18 | +18.9 |
| 3 & 8 | Ne | So 24 vs 15 / 42 | DC 3 vs 26 / 43 | +37.5 |
| 3 & 11 | Tu | LT 14 vs 15 / 16 | Be 10 vs 23 / 23 | +25.1 |
| **4 & 12** | Te | So 29 vs 36 / 45 | Di 13 vs 14 / 20 | **−5.3** |
| 4 & 5 | Be | Te 20 vs 11 / 25 | Ag 10 vs 23 / 25 | +44.0 |
| 4 & 7 | Di | Ag 7 vs 5 / 7 | Ne 0 vs 3 / 3 | +64.3 |
| 5 & 11 | So | Be 19 vs 10 / 21 | Te 3 vs 16 / 16 | +62.1 |
| 6 & 9 | Wh | Be 12 vs 10 / 13 | DC 2 vs 5 / 6 | +32.7 |
| 7 & 10 | DC | Tu 7 vs 6 / 7 | Di 2 vs 4 / 4 | +32.1 |
| 8 & 12 | Tu | Te 21 vs 8 / 22 | Th 14 vs 13 / 18 | +26.8 |
| 8 & 10 | DC | Be 12 vs 11 / 15 | Di 2 vs 3 / 3 | +20.0 |
| 9 & 11 | Ag | LT 1 vs 0 / 1 | So 0 vs 1 / 1 | +100.0 |

The mean difference was **+37.49 points**, counting each
comparison equally. Eleven pairs had both between-listener
differences in the predicted direction. For 228 out of 488
matched comparisons on individual filenames the listeners
acted differently. **188** favored the bird for whom that
category had paid the day before, 40 the other one.
Trials, birds and stimuli can recur across comparisons.
All 12 listeners contributed. Their matched test dates
were 3–163 days apart.

## Checks

| Selection | Correct | Ties | Wrong | Mean difference |
|---|---:|---:|---:|---:|
| Primary | 14 | 0 | 1 | +37.5 pp |
| Different boxes | 9 | 0 | 1 | +37.7 pp |
| Within 10% of day position¹ | 8 | 2 | 1 | +27.4 pp |
| First 200 starts only | 5 | 2 | 0 | +39.9 pp |
| Include repeats, mean per file | 39 | 7 | 5 | +22.9 pp |

¹ Position is trial number divided by number of trials,
both counting from zero. Dropping any listener left an
advantage of 32.0 to 41.6 points. All planned targets
were reached.

* Reverse directions jointly for comparisons sharing
  today's category. Of 1,024 flips, two reached the
  mean contrast and eight the assignment score.
* Reassign yesterday's target among switches with the
  same current one, preserving the counts and checking
  both intersections again. With the actual schedule
  included once, 1/100,000 matched the mean difference
  and 21/100,000 matched the assignment score. There
  were 6–21 eligible comparisons with a median of 14
  under the shuffle. These are one-sided sensitivity
  checks under exchangeability assumptions. The schedules
  were observed and may have been constrained.

The exact filenames control the choice of examples under
the assumption that the same basename means the same
stimulus. We do not have all emitted waveforms. Prior
exposure to constituents, ordering, day position, apparatus
and historical training can still differ. The comparisons
were selected for common support and represent only a
small fraction of possible pairs. This is a retrospective
test in the same data that suggested this question.

Run `python run.py` in the 0471 environment.

**What changed.** When comparing confusion across
listeners, keep the previous task even with identical
stimulus lists and the same current goal.
