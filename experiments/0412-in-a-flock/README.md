# 0412 · Listening in a flock

Across the later days of one eight-finch flock, both directions
passed the [timing rule](../0410-time-to-evidence/) for **all four
partner links and none of 24 other links**. In the rooks the same
rule flagged only **one of 11** partner links both ways. It fails
the [planned test](PLAN.md) as a general partnership detector.

[Measurements](results.json) · [Rook timing](../0340-social-timing/) · [Finch dates](../0342-other-flocks/)

## Test every possible pair

Ignore all other birds and take the two individuals' call times
in each file. The flag asks for enough starts after two seconds
of joint quiet, and a stable positive excess of 100–800 ms replies
above a local rate. In this setting two birds can respond to a
third we deliberately left out. Labels of partners come from a
separate table. A link within a triad counts as a partner link.

| Group | Partner links | Both | One | Neither | Other links | Both | One | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Finches day 1 | 4 | 2 | 1 | 1 | 24 | 9 | 8 | 7 |
| Finches days 7, 11, 18 | 4 | 4 | 0 | 0 | 24 | 0 | 1 | 23 |
| Finches pooled | 4 | 4 | 0 | 0 | 24 | 1 | 10 | 13 |
| Rooks A | 9 | 1 | 4 | 4 | 96 | 0 | 6 | 90 |
| Rooks B | 2 | 0 | 1 | 1 | 19 | 0 | 2 | 17 |

The eight finches are the same on every row. Day-one labels
describe eventual partners. Earlier work on this flock already
reports the change in interaction structure with pairing. All
finch links, all rook partner links and 103/115 other rook links
had enough data for both flags. Too little evidence counts as no
flag. Each of the two shorter seven-minute recordings in
[0395](../0395-separate-pairs/) has fewer than 25 matched starts
in at least one direction, and every 15 s clip has zero in both.
None reaches the required eight five-minute blocks. Flags are
descriptive with no correction across a network of links.

## A different task if the bird has a partner

Pick the strongest candidate among everyone else. Scores use
the less responsive direction except in the first column, which
counts all coincidences at up to one second, divided by the
geometric mean of the birds' call counts. Missing scores rank
below measured ones. Count either other member of a triad.

| Paired birds | Coincidences | Weaker excess | Weaker lower limit |
|---|---:|---:|---:|
| Finches day 1 | 1/8 | 3/8 | 3/8 |
| Finches later | 8/8 | 8/8 | 8/8 |
| Finches pooled | 8/8 | 8/8 | 8/8 |
| Rooks A | 10/12 | 8/12 | 4/12 |
| Rooks B | 3/4 | 4/4 | 0/4 |

Against alternatives of the partner's sex, minimum excess wins
86.8% of comparisons in A and 100% in B. The lower limit is
sensitive to call volume and sample size. A high rank can occur
even if there is little positive evidence of a response. The
other bird's proximity, missing labels and events affecting both
can all matter. These results reuse already analyzed groups.

Run `run.py` after 0340, 0342 and 0395 using the 0410 environment.
Tests cover triads, tied ranks, filtering the roster, and absence
of predictions.

**What changed.** Keep normalized coincidences for ranking the
rooks. Use the direction flags to describe changes in timing,
with separate checks of whether uncounted flock members explain
those changes.
