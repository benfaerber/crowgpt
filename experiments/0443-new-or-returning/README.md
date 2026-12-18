# 0443 · Has this wild nest been heard before?

**The first call often fools the model.** Use all earlier
recordings in each wild rook colony to fit the sound
classifier of [0442](../0442-hearing-a-nest-again/).
A previously heard nest's first marked call on a new day
gave higher confidence than a new nest's first call **59.7%**
of the time. The [plan](PLAN.md) required 65% and a shuffle
tail ≤.05. We missed both. [Detailed results](results.json)

## Test each new day before updating the model

A returning nest had a named example on an earlier date in
this site. A new nest had no such example, even if observers
had previously heard the bird in some other context. Compare
each returning nest to each new nest that day. Confidence
means the largest class probability, even on mistakes.
Credit half for ties, then average over mixed days within
each site, then equally over sites. Holding the number of
returning nests fixed each day, 2,816/20,000 assignments
reached or beat 59.7%, including the actual one. Days
reuse nests and training data. This describes how unusual
the ordering is under within-day exchangeability.

| Which score ranks a returning nest higher? | A, ten days | B, one day |
|---|---:|---:|
| First marked call, classifier | 52.8% | 66.7% |
| Distance to nearest centroid, first call | 45.8% | 57.1% |
| First, require three training examples | 54.8% | 71.4% |
| Duration, first | 45.5% | 48.4% |
| Channel and level, first | 36.6% | 41.3% |
| Nearby unmarked sound, first | 54.6% | 33.3% |
| Mean confidence across calls | 75.1% | 60.3% |
| Median confidence | 76.0% | 66.7% |
| Maximum confidence | 64.1% | 66.7% |

For distance use the negative Euclidean distance in the
training-standardized feature space. Requiring three
training examples excludes seven returning cases in A and
one in B. Aggregation uses the **observer's grouping** of
all a nest's calls that day, even if they were spread out.
Taking the median wins on this comparison. We have already
seen these results and did not reserve a third colony.

## Cost of attaching a name too soon

Count the first trial for each nest and new day. Require
maximum probability ≥.5 for acceptance. This threshold was
fixed in advance. The model never had a class for a new nest.

| Trials | A | B |
|---|---:|---:|
| Previously heard | 38 | 9 |
| First choice correct without cutoff | 12 | 3 |
| Nearest centroid correct | 7 | 3 |
| Accepted among previously heard | 15 | 4 |
| Accepted with correct identity | 8 | 2 |
| New nest | 34 | 7 |
| Accepted in error among new | 6 | 2 |

Among 27 accepted calls there were ten correct names, nine
wrong names for returning nests, and eight new nests. Returning
and new sites overlap strongly in confidence. At A the median
first score was .368 vs .318, at B .470 vs .438.

Run `python run.py` with 0442's two local feature files.

**What changed.** Require explicit error counts on newcomers.
A model that ranks the right choice highly among known nests
can still give the wrong name on most accepted first calls.
