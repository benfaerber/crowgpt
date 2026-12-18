# 0503 · Two older rules

**Choices carried a trace of the order of two older
rules.** Both listeners had earned food on both categories.
Neither category had paid yesterday. On the same task,
given examples with the same inferred openings, listeners
showed a relative preference for the more recently rewarded
category. The average advantage was **9.04 percentage
points**. It was positive for **50 of 62 listener pairs**.

[Plan](PLAN.md) · [Results](results.json) ·
[Matching yesterday's rules](../0502-transfer-across-voices/)

## The comparison

Use the 112 switches between consecutive undisputed days.
Take two birds with the same target today. Find two other
types X and Y where the first bird last earned food for X
more recently than Y and the second bird did the reverse.
Both birds must have earned food for both types on earlier
undisputed scheduled dates. Require all four dates at least
two days back. Requiring three days still gives an effect.

On today's first presentations of filenames, match each
type by inferred opening recording, as in 0502. Average
waits within an opening and give common openings equal
weight. For bird A take X minus Y. For B take Y minus X.
Average those two differences. A general difference
between birds or a shared preference for X cancels.
A result above zero recovers the assignment of the
two histories. A tie gives half credit. Average over
contrasts within listener pair, then over pairs.

* 634 contrasts across 12 listeners and 11 current tasks.
  Of these 416 were correct, 18 tied and 200 reversed.
  Giving pairs equal weight, assignment accuracy was
  **68.8%**. The 9,046 matched opening uses include
  extensive repetition. Only 31% of contrasts had both
  listeners individually preferring their own later rule
  after weighting. The main result concerns their relative
  preferences.
* Removing each listener in turn left 6.97 to 11.00 points.
  Removing each current target left 7.11 to 11.99 points.
  Two of 612 previous payment dates were more recent in
  the wider logs. Excluding all 13 affected comparisons
  gives 9.03 points. The wider logs also reveal previous
  payments in 138 switch × type cells with none in the
  scheduled data. Count the early NC label as a potential
  nest call here.
* Give each listener a random order over call types.
  Apply it to the same eligible sets on every date and
  reconstruct the pairs with opposite orders. Neither
  the contrast nor the accuracy was matched in 19,999
  draws. This clears the planned checks. The middle 95%
  of contrasts was −4.91 to +4.91 points. These shuffles
  preserve dependence across tasks on a given listener's
  ranking but can be incompatible with the schedules.
  They are a sensitivity test on existing data.

## When does it fail?

| Restriction | Pairs | Contrasts | Assignment | Advantage |
|---|---:|---:|---:|---:|
| Primary | 62 | 634 | 68.8% | +9.0 pp |
| Different test boxes | 48 | 474 | 70.0% | +9.4 pp |
| Same target yesterday too | 16 | 67 | 65.2% | +5.9 pp |
| At least three days back | 59 | 504 | 66.3% | +6.5 pp |
| More recent earned no more food¹ | 35 | 118 | 73.7% | +7.0 pp |
| More recent had no more target trials¹ | 36 | 139 | 72.6% | +6.2 pp |
| X and Y in same functional family | 32 | 60 | 69.7% | +5.7 pp |
| Neither related to today's or yesterday's rules | 58 | 322 | 74.7% | +9.7 pp |
| At least three matched openings of each type | 60 | 464 | 76.2% | +11.6 pp |
| Within a tenth of day position | 57 | 312 | 64.3% | +9.7 pp |
| First eligible example per opening today | 62 | 634 | 67.3% | +8.1 pp |
| Voice × type never eligible per 0501 | 28 | 42 | 64.1% | +8.7 pp |
| Match by exact filename | 6 | 23 | 84.2% | +19.6 pp |
| Match by exact filename, include repeats | 32 | 83 | 53.8% | +2.3 pp |
| Match by opener, include repeats | 62 | 762 | 66.3% | +7.9 pp |

¹ Require the condition in **both** listeners. Count all
earlier starts in undisputed scheduled sessions. Day
position uses fractional start index. The identical-name
checks have limited overlap and give very different answers
with and without repeats. Opening matches allow the rest
of the stimulus to differ. See [0500](../0500-whats-in-a-filename/)
for their validation and limits.

## Past and future

For a positive reference let the two more recent types
be the two birds' respective targets yesterday, keeping
the requirement of prior food for all four. For a control
use categories yet to earn food in the scheduled data,
ordered by **upcoming** first payment, predicting the
nearer date. Repeat without any prior payment even outside
the schedule and without either bird's next paid category.

| Direction | Pairs | Contrasts | Assignment | Advantage |
|---|---:|---:|---:|---:|
| Yesterday | 60 | 100 | 90.3% | +28.5 pp |
| Future | 64 | 643 | 52.9% | +1.8 pp |
| Future excluding next | 59 | 481 | 56.4% | +3.4 pp |
| Future excluding earlier payments | 47 | 264 | 50.5% | +1.0 pp |
| Future excluding both | 43 | 192 | 52.9% | +0.9 pp |

Run `python run.py` after 0500, with 0501 available.

**What changed.** Include older reward history even among
previously rewarded categories. The order contrast survives
some checks against prior amount of training. It cannot
separate elapsed time from intervening experience.
