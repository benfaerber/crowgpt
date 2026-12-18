# 0390 · Changes in calling pace line up

**Matching the two whales' periods in time reduces their average
difference by 102 ms** compared with crossing the same periods.
The difference is positive on 11 of 13 dates and on one additional
date with only nine comparisons. This is a candidate for shared
changes in pace. Whether the whales adjust to one another is open.

[Plan](PLAN.md) · [Results](results.json) · [Steady-clock challenge](../0391-steady-clock/)

## A comparison that holds both voices and all four periods fixed

Find two whales starting codas within a second of each other.
On each whale's clock measure the period immediately before the
start and the period immediately after. Each of those periods must
be 2–8 s. There is no requirement that any other starts line up.

Suppose one whale goes from 4 s to 3 s and the other from 5 s to
3 s. The two earlier periods differ by 1 s and the two later periods
by zero. Average mismatch 0.5 s. Compare the first whale's earlier
period with the second whale's later period and vice versa. Now the
average mismatch is 1.5 s. That gives a gain of 1 s. Two whales
holding fixed periods would score zero regardless of how closely
they start together. This statistic measures overlap of the changes
in pace, with a negative value for opposite shifts.

## Observations

[0388](../0388-between-the-beats/) defines admissible records. Count
each nearby pair once, average within bout, then within date, then
equally across dates. A coda or interval can enter multiple pairs.

| Included | Comparisons | Bouts | Paired mismatch | Crossed | Gain |
|---|---:|---:|---:|---:|---:|
| Main sample | 456 | 98 | 640.8 ms | 742.5 ms | 102 ms |
| Two voices only | 229 | 62 | 714 | 838 | 124 |
| Omit most recorded unit | 267 | 62 | 671 | 765 | 93 |
| Starts within 0.5 s | 309 | 85 | 681 | 798 | 117 |
| Starts within 1.5 s | 507 | 99 | 653 | 756 | 103 |
| Exclude starts under 50 ms apart | 431 | 97 | 658 | 758 | 100 |
| Only 3–5 s periods | 261 | 66 | 309 | 374 | 65 |
| Additional date | 9 | 4 | 297 | 422 | 124 |

The main 95% date interval is +39 to +175 ms. The exact date
sign test gives p = .0022 under independent, symmetric date effects.
Omitting each date leaves +78 to +114 ms. Pooling all 456
opportunities gives +77 ms. There are 195 positive, 116 negative and
145 zero scores. Changes are in the same direction only 54.2% of
the time by the primary weighting (date sign p = .244). The magnitude
of changes matters. On the additional date the pooled signs of
the changes agree 8/9 times. This small check meets the stated
direction criterion. It is insufficient to demonstrate generality.

## Keep the rhythms intact

Shift each uninterrupted train's list of periods by a random number
of places and start it at the original time. This keeps **every
period**, both endpoints and the cyclic order. Find all qualifying
pairs again in each simulated collection. Their number averages 323
on 12.35 dates. Over 9,999 draws the average gain is +10 ms, central
95% −77 to +104 ms. The one-sided plus-one p is .0276. Independently
reversing or keeping each sequence gives +16 ms and p = .0126.
Both references can disrupt a shared local pace unrelated to
communication. These are planned tests in an exploratory series.
No family-wide significance is claimed.

Run `run.py` with the 0388 tables. The unchanged first state of the
simulation must exactly reproduce the main count and mean, and a
separate test compares all possible rotations to a direct loop.

**What changed.** Investigate shared tempo changes despite weak
[forecast gains](../0389-next-click-train/). Test whether two
independent whales following steady clocks could produce this
advantage through the way the close starts are selected.
