# 0149 · Could a stopping rule mimic planning?

**Yes for much of the fourth-caw prediction. The simple rule fails later.**
This is an exploratory test prompted by 0147, using the same split.

[Plan](PLAN.md) · [Model results](results.json) · [Matched checks](check.json) · [Reproduction](../0147-how-early-is-count-predictable/README.md)

## A competing explanation

Assume there is a chance per second that a sequence stops. A faster
caller has a shorter wait before the next call. This alone can make a
longer sequence more likely. The model makes a fresh decision at each
position and never selects a total count in advance.

For each position k from 2 to 5, fit a constant continuation probability
among training runs that reached k. Compare with a time-dependent rule
using the first inter-onset interval T in seconds as a proxy for the next
wait. Its probability of continuing is exp(−rate × T). Fit one rate per
position by minimizing recordist-weighted log loss. A third model lets
the exponent on T vary by position. All these rules allow the baseline
stopping rate to depend on current count. This is not a direct measurement
of a waiting-time process.

## What happened in the test recordings

| First interval | Fourth given three, observed | Model | Fifth given four, observed | Model |
|---|---:|---:|---:|---:|
| Under 400 ms | 81.8% | 73.0% | 58.6% | 70.2% |
| 400–499 ms | 66.2% | 65.3% | 59.5% | 61.7% |
| 500–599 ms | 59.5% | 59.7% | 65.8% | 55.8% |
| 600–699 ms | 51.0% | 54.4% | 60.7% | 50.2% |
| At least 700 ms | 47.8% | 46.4% | 64.6% | 41.6% |

The first target includes 4,253 runs, the second 2,773. The groups
condition on reaching three or four caws respectively. Use inverse
recordist frequency within each full target set before binning. The bins
are descriptive. Cluster resampling keeps each contributor together.

For the fourth, the time rule improved log loss by .0418 bits over a
count-only probability (95% interval .0260–.0575). The two-caw acoustic
and timing model gained only .0089 more (−.0147 to +.0316). It is hard to
distinguish their performance. For the fifth the time rule lost .0439
bits against the count-only probability. The fitted pace exponent was
1.25 at three but only 0.12 at four. Across counts 2–6+, allowing a
different exponent per position gained .059 bits over the simple rule.
These exploratory intervals do not adjust for choosing the question
after the earlier results.

## Within the very same recordings

Among 161 held-out files with runs of three, four and five or more calls,
the three-call group started 37.6 ms slower than the four-call group
(95% interval 7.6–66.4 ms). The four-call group started 5.9 ms slower
than five or more (−22.8 to +34.3 ms). The difference between those
two contrasts is uncertain at +31.7 ms (−17.5 to +79.6, 97 recordists).
A sharp transition at four is unproven. Species, sender identity, editing,
changing activity, and the definition of a run can affect comparisons.

## What changed

The early pace effect alone is insufficient evidence for count planning.
Evaluate richer models against position-specific stopping rules. A useful
new independent test would measure whether a receiver responds differently
to matched sequences with different counts at a similar starting pace.
