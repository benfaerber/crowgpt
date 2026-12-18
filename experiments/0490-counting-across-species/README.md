# 0490 · Counting across species

**An example from a different species helps calibrate the
decision.** Trained on artificial groups of wild rook calls,
the model identified three versus five jackdaw callers with
66.95% balanced accuracy. Going in the other direction it
identified three versus five named rook nests with 64.875%,
just short of the 65% target. Uneven contributions weakened
both results considerably.

[Plan](PLAN.md) · [Results](results.json) ·
[Two gaps](../0458-three-or-five/)

## An unordered set of 15 calls

For each call, sort the 14 dissimilarities to other calls,
setting the smallest to zero and largest to one by linear
rescaling. Use the means and standard deviations at ranks
2 through 13 across the 15 calls, 24 features in all.
Fit logistic regression on the other species. Both counts
have equal weight, as do dates within sites and sites within
each species. Use 1,000 new draws per count per date or
recording group. A call occurs at most once within a set
but many times across sets. Sample the three birds
independently of the five from the same eligible birds,
then five or three calls without replacement per bird.
For jackdaws use two recording groups T5 and T6. For wild
rooks use four dates at A and two at B.

| Primary, untrained whole-call comparison | Jackdaws | Rooks |
|---|---:|---:|
| Three correct | 59.7% | 63.9% |
| Five correct | 74.2% | 65.9% |
| Balanced accuracy | 67.0% | 64.9% |
| Within-date or group ROC area | .716 | .707 |
| Range of balanced accuracies | 56.1–77.8% | 59.3–78.4% |

For the same draws [0458's](../0458-three-or-five/) rule
reached 61.2% and 58.7%, getting just 35.7% and 30.6% of
trios right. The learned threshold corrects much of that
bias. In the first jackdaw group it still gets only
41.5% of trios right.

| Other balanced accuracies | Jackdaws | Rooks |
|---|---:|---:|
| First 75 ms, untrained | 59.8% | 51.9% |
| Full call with 0445 weights | 62.5% | 63.0% |
| First 75 ms with 0445 weights | 67.1% | 52.7% |
| Duration | 55.6% | 51.7% |
| Level | 48.3% | 43.8% |
| Shuffle names before grouping | 50.4% | 50.5% |
| Uneven 3/5/7 vs 1/2/3/4/5 | 53.5% | 56.6% |

Within recording, the primary result for wild rooks
was 62.2%. Where background was available, the weighted
75 ms model gave 50.7% on signal and 49.5% on background.
Both are weak. This comparison says little about the
whole-call measurement. Sound can include position,
recording conditions and behavior. The resampled sets
are dependent, with only a few original groups.

Run `python run.py` with 0458's inputs. The comparison
called untrained still uses feature scales from captive
rooks. The count classifier is always fitted.

**What changed.** Report accuracy separately for equal
and unequal contributions. A classifier trained with
three or five examples per bird can rely heavily on
that design.
