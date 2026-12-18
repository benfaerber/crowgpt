# 0340 · Can call timing reveal a rook's partner?

**For 13 of 16 partnered rooks, the bird with the strongest timing
match was a documented mate.** Every other bird in the colony was
eligible. The rule didn't know sex, partner identity or group size.
It did need start times and the identity of each caller.

These were 22 captive rooks. The main test used 10,621 named calls over
28 dates. The comparison is with a separate table of social relationships
in the same study. A researcher who knew the birds helped identify the
callers. The result is an association in those records. It cannot show
which particular calls were answers or what any call meant.

[Plan](PLAN.md) · [Full results](results.json) · [Second calculation](audit.json)

## How to read a match

Count how often the two birds began calling within one second of each
other, in either order. Divide by the geometric mean of their total
numbers of calls, so prolific callers don't automatically win. For example,
one pair called 333 and 133 times. They started within a second of each
other 61 times. Their score of 0.29 put each first on the other's list.
They were two members of a triad. The third member's top match was
outside that triad.

A bird could have two partners. We included **every** link in both
three-bird groups. There were also five two-bird groups and six birds
without a listed mate. The rule still nominates someone for an unpaired
bird. Of six mutual first choices, five were real links. That recovers
only five of eleven true links. Most close calls were between nonmates,
447 of 1,574 close combinations were between mates, and combinations
can reuse calls. Pair identity emerges over many observations.

## The planned comparison

Given a focal bird, does its mate score above an alternative of the
mate's sex? Count ties as half, then average over alternatives, mates,
and finally the 16 paired focal birds. Chance is 50%. Within a triad
the other mate never counts against the focal bird. This differs from
picking one winner among everyone, the simpler follow-up reported above.

| Start-time comparison | Colony A, 12 focal | Colony B, 4 focal | Pooled | 95% date interval | Exact adjusted p |
|---|---:|---:|---:|---:|---:|
| At most one second | 96.5% | 100% | **97.4%** | 78.4–97.4% | 0.000000157 |
| Over two through twelve seconds | 77.5% | 70.8% | 75.8% | 59.4–80.9% | 0.0051 |
| First second relative to the later rate | 98.8% | 62.5% | 89.7% | 75.8–90.8% | 0.000043 |

All three met the [planned threshold](PLAN.md). The third measure
compares the count in the first second to one tenth the count at
2–12 s, adding one to each to temper sparse cases. The last column
corrects for all three tests using Holm's method.

We shuffled the social assignments within sex and colony 199,999 times,
preserving the pair and triad structure and the real calling schedules.
None matched the 97.4% result. A second implementation went back to the
zipped tables and counted **all** possible assignments. Only two of
2,116,800 in A and two of 36 in B scored at least as high, giving four
of 76,204,800 combined. These are equally likely under a specific
exchangeability assumption. They are not independent flocks. B alone
gives p = 2/36 before correction and only 56.3% on even-numbered dates.
The date bootstrap redraws entire dates within each colony. Its interval
describes sampling new days with these birds, not new colonies.

## What survived

| Same-sex alternative comparison | A | B |
|---|---:|---:|
| Ignore lags below 100 ms | 96.5% | 100% |
| Limit repeated coincidences in a clock second | 95.1% | 100% |
| Both birds calling after 5 s of their own quiet | 86.5% | 79.2% |
| Adjacent different callers, starts 0–500 ms after the first ends | 95.1% | 100% |
| Count close calls without normalizing | 91.7% | 100% |
| Dates active together | 52.1% | 41.7% |
| Pick the more frequent caller | 53.2% | 83.3% |

Dropping a whole social group at a time in A gave 94.7–100%.
Allowing alternatives of any sex gave 93.1% in A and 95% in B.
The cap is one coincidence per ordered pair per second of the earlier
onset. In the adjacency test, any intervening annotation breaks the
match. Song, unknowns and choruses never earn a match.

We used colony A in 2020 and B in 2022. In A one bird changed partners
in 2021, with no precise change date. Applying the same rule to the
other 14 birds in 2021 gave 85.2%, including ties for silent birds.
One date supplied most of those calls. This is a check on later
recordings with returning birds.

## What could explain it?

Partners share perches, nests, routines and disturbances. It may be
easier for an observer to identify two birds known to sit together.
Song labels also depend partly on the surrounding sequence. Missed
overlaps and unnamed choruses could change which links survive.
A common event could start two calls. The test uses neither proximity
nor the notes about what the birds were doing. Omitting a variable
doesn't remove it as a cause.

[0328](../0328-outside-evidence/README.md) asked whether a call after
five quiet seconds drew an answer and whether a usual companion was
overrepresented. The companion test used few openings and inferred
neighbours. Here the target is a relationship across many calls,
including active exchanges. No inference about an individual opening
follows from the graph.

## Reproduce

Use the original 107 nonempty clean label tables from 0328 and their
zip under the same data root. No audio, GPU or network is needed.
The partner sets were transcribed from the study's supplementary
Table S1 and checked against Figure S5, including the two same-sex
birds in one pair and both triads. The local provenance note is
[here](../../data/experiments/0340-social-timing/ORIGIN.md).
The reader checks a digest of the inputs in filename order.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0340-social-timing
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
"$py" "$d/audit.py"
```

The exact calculation and unrestricted top nominations are post-plan
checks. The tests exercise boundary lags, barriers, triads, ties, zero
calls and the sex-preserving null. The main run rebuilds all counts,
scores, sampled graph tests and 10,000 date resamples. The audit checks
the inputs again from the archive, uses a separate transcription,
counts every combination directly and enumerates whole social graphs
with integer rank points. The two implementations were written by
the same analyst.

**What changed.** For known birds, keep the caller and precise start
of every call. A per-recording count loses useful social information.
Use these rankings as a check for recovered voices on new dates. Avoid
turning a match into an addressee label.
