# 0470 · Do different birds make the same mistakes?

**Slightly, by caller.** When a zebra finch waited on one
unrewarded example and interrupted another of the same call type,
its peers' mistakes on other examples predicted which it would
wait on **51.84%** of the time. Controlling for the caller, the
same filename had no detectable advantage (49.79%). Neither result
would let us reliably guess a single bird's decision.

[Plan](PLAN.md) · [results](results.json) · [implementation](peer_errors.py).
Run `python run.py` with NumPy and Numba after
[0469](../0469-decisions-on-the-last-day).

## How the predictions work

Start with 63,439 first logged presentations, excluding unknown
sources and the disputed date. On 37,528 the bird waited, costing
time and receiving no food. A peer is a bird in **another box**.
Subtract the local wait rate within each listener, day and call
type, in blocks of six such trials in order (short last block
included). The second test also groups by source. For each trial
sum the peer deviations in the planned set and divide by the
number of peers' observations plus four. Use zero if none.

For the planned statistic multiply each prediction by the local
deviation on that trial and average within bird then across birds.
For a more readable measure compare every discordant pair within
block, awarding half for a tie. Average ranks within bird first.
These pairs overlap. Use the shuffled statistic for the test.

| Eligible peers' examples | Trials with peers | Mean product | Above zero by bird | Pair rank | Upper tail |
|---|---:|---:|---:|---:|---:|
| Same target, foil and caller, other filename | 62,992 | .000550 | 10/12 | 51.84% | 1/10,000 |
| Same target and filename, centered within caller | 9,125 | −.000022 | 4/12 | 49.79% | 6,594/10,000 |
| Other targets, same foil and caller, other filename | 63,439 | .000263 | 12/12 | 51.04% | descriptive |

Shuffled waits 9,999 times inside each comparison block, predicting
afresh each time, with the real arrangement included once. The
first test clears .025 and is positive in all four boxes and for
9/11 foil types. The second test had many ties. Only 5,602 trials
had both eligible peers and some local response variation.

## Does the prediction survive other selections?

| Trials used for both training and scoring | Same target, caller | Same filename | Other target, caller |
|---|---:|---:|---:|
| Final test dates | 52.49% | 49.66% | 50.19% |
| First half of each day | 50.14% | 50.05% | 50.49% |
| Second half | 52.45% | 49.85% | 49.19% |
| Including rejected trials | 51.12% | 49.94% | 50.92% |

The apparent concentration late in training is suggestive.
First-presentation availability, recording source, exposure and
task all vary. The smaller early effect and larger later effect
have not been separately compared by a planned test. Success
against the shuffle assumes local exchangeability. A shared
recording artifact could produce agreement. A basename change
need not mean every constituent sound changed.

## What changed

There is a small, reproducible component of difficulty within
a call type across listeners. A model of the sound should have
to beat that caller baseline. Exact filename matching alone
looks unpromising. Keep the two listeners outside the study's
analysis sample out of behavioral conclusions. The study mentions
an injury for one, and the other has only a partial task series.
