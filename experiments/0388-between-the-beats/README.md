# 0388 · Sperm whales start near one another's beats

During established runs of clicks, **740 of 916** starts by a second
whale fell in the outer quarters of the interval between two successive
starts by the first. Exactly even phase gives 50%. The tendency
appears on 12 of 13 dates. The behavior of overlapping calls is already
documented. This test measures the shape of that alignment while
both voices are in the middle of a run.

[Plan](PLAN.md) · [Results](results.json) · [Forecast check](../0389-next-click-train/)

## What one interval tells us

A coda is a sequence of clicks. Suppose a whale starts successive
codas at 10 and 14 seconds. A second whale starting at 10.5 seconds
is close to the first beat. One starting at 13.6 seconds is close
to the second. Both are in the outer quarters. A start at 12 seconds
falls midway between beats. Take the cosine of the fraction of a
cycle elapsed, scaled to a full circle. It approaches +1 at either
beat and −1 at the midpoint. Average within bout, then within date,
then across dates. The same start can contribute to both directions
and several different pairs in a group. **Dates** carry the sign
test, not individual starts.

| Rule | Intervals with a start, counting each start | Bouts | Outer quarters | Mean cosine |
|---|---:|---:|---:|---:|
| Sustained 2–8 s spacing | 916 | 96 | 80.8% | .572 |
| Two voices only | 418 | 57 | 88.8% | .549 |
| Remove most recorded social unit | 484 | 60 | 86.8% | .575 |
| Sustained 3–5 s spacing | 433 | 59 | 89.8% | .650 |
| Include run edges | 2,094 | 144 | 77.2% | .548 |
| Exclude starts within 50 ms | 874 | 95 | 79.9% | .527 |

Require a valid interval immediately before and after the focal
interval, and a valid interval on each side of the other whale's
start. Main 95% date interval .422–.693, one-sided date sign
p = 2/8,192, all date omissions .544–.628. Rotating whole bouts
in phase gave zero of 99,999 as high. The sign null assumes independent
dates with symmetric scores. The rotation reference assumes uniform
relative phase. Some animals may recur across dates. Pooling starts
instead gives .505. Longer intervals contribute more middle starts
(4.83 s mean versus 4.31 s near edges). Narrowing to 3–5 s largely
removes this length difference and strengthens alignment.

## Could regularity and a shared start suffice?

Simulate 1,000 collections of independent trains with each bout's
observed voice count, observed span and empirical distribution of
2–8 s periods resampled from that bout. Intervals vary by up to 1 ms
extra to avoid artificial ties. Give every voice a common start or
stagger starts uniformly within an initial period. Apply the same
interior rule. Across simulations the common start gives a mean
cosine of .185 (central 95% .092–.272) and staggering gives −.002
(−.108 to .103). None reached the observed value. These simple
renewal processes lose tempo drift, pauses, starts within the bout,
individual pace and shared cues. They only exclude a narrow explanation.

The extra recording day gave 15 comparisons, all near the edges
(mean .753) but only **two** contributing bouts, short of three
required for the separate check. The main criterion passes. The
replication criterion does not.

## Table audit and reproduction

The table with explicit bouts has 3,933 rows, 23 tags and 269 bouts
on 14 dates. It shares 3,736 tag, local speaker and rounded interval
signatures with an earlier table of 3,840 rows. Also 3,705 tag,
speaker, start and duration signatures match. The additional day
has 134 rows on one tag missing from the earlier table.
Treat other differences as revisions. Keep caller numbers local
to one bout. Exclude 15 inconsistent click records and both sides of
seven exactly tied onsets. Excluded rows break sequences. No
recordings were re-annotated. Run `run.py` with NumPy and the local
tables described in the corpus inventory. The simulated comparison
is unit-tested against the direct event loop.

**What changed.** Use alignment as a benchmark with easy counterexamples.
It is strong even away from the edges of a bout. It does not tell
us which whale adjusts, whether a shared cue drives both, or what
a coda means.
