# 0496 · Does the exception last overnight?

**Four of five** listeners violated their original rule
more often on return when a call had been an exception
the day before. The average increase was **18.6 percentage
points**. This misses the target of all five increasing.
One bird showed a very strong effect in just one direction.

[Plan](PLAN.md) · [Results](results.json) ·
[First encounters](../0495-first-voice-in-a-reversal/)

## Hold today's rule constant

On the reversal day, some files kept their original
assignment to wait or interrupt, while others had the
opposite one. A wait could give the bird feedback on the
assignment. The next day all followed the original rule
again. Count how often the bird violated that rule on
the **first** presentation of each file on the return
day. Restrict to basenames present on both dates.
Compare within the same type of call, first formerly
reversed, then stable. Count both kinds of error.

| Listener | Interrupt when waiting could pay | Wait when interruption is correct | Mean difference |
|---|---|---|---:|
| 1 | 17/40 vs 3/40 | 5/40 vs 4/40 | +18.8 pp |
| 2 | 6/40 vs 0/40 | 9/40 vs 10/40 | +6.3 pp |
| 5 | **38/40 vs 1/40** | 3/40 vs 1/40 | +48.8 pp |
| 6 | 3/13 vs 2/21 | 29/40 vs 16/40 | +23.0 pp |
| 7 | 0/22 vs 0/20 | 27/40 vs 30/40 | −3.8 pp |

These are the five listeners with at least 50 former
exceptions and both directions observable. The first
column of responses gave +31.2 points with equal weight
per listener, the second +6.0. Giving both equal weight
per bird and then averaging over birds, two of 32 sign
flips gave at least the observed difference. This assumes
exchangeable signs. Files and speakers recur across birds.

Among listeners 3 and 4 only nine former exceptions each
recurred and only in the first direction. Their contrasts
were 0/9 vs 1/36 and 7/9 vs 9/36. Listener 8, outside
the study's main sample, showed +13.4 points over both
directions.

## Timing and earlier behavior

| Same file sets, different presentations | Listeners positive | Mean difference |
|---|---:|---:|
| First on earliest logged reversal | 4/5 | +11.2 pp |
| Last on earliest logged reversal | 3/5 | +13.3 pp |
| First on selected reversal | 4/5 | +12.2 pp |
| Last on selected reversal | 4/5 | +21.6 pp |
| First on return, primary | 4/5 | +18.6 pp |
| First on return, matched within 10 starts | 4/5 | +19.7 pp |
| First per speaker and type on return | 3/5 | +17.5 pp |
| First 50 starts of return | 4/5 | +7.5 pp |
| Later starts of each file on return | 3/3 | +23.7 pp |
| All presentations on return | 5/5 | +20.7 pp |

For the matching check take the closest first presentations
without replacement in the same trained category, resolving
ties by earlier former-exception then earlier stable trial.
The reversal dates differ only for listener 1. "Error" on
those dates always refers to violating the **original** rule.
It could have been the correct action for the task that day.
The first reversal trial of one file can follow many
presentations of other files from the same speaker.

The excess on return over the earliest reversal first
presentations was +7.4 points, equalled or beaten under
9/32 sign flips. On former exceptions, compare the first
return decision after a last reversal violation vs a last
reversal adherence to the original rule. Holding bird,
type and voice fixed, there were 25 informative groups
and the mean increase in violation rate was 12.6 points
giving groups equal weight within listener. On stable
items it was larger, 27.7 points over 23 groups. Persistent
differences in item difficulty or response tendency could
produce such associations.

Run `python run.py` with the input from 0494. We have
neither independently measured sound delivery nor a
randomized reassignment of the same voices as exceptions.
Familiarity and prior frequency differ by condition.

**What changed.** The interruption errors deserve a closer
look, particularly listener 5. The measured result alone
cannot distinguish learning specific exceptions from
systematic differences between the two sets of calls.
