# 0527 · Keeping the longer call

A duration-first rule reproduced **3,346 of 3,784**
exclusions with **11** false exclusions. It missed the
target for sensitivity. More importantly, which calls
survive can change a turn-taking statistic substantially.

[Plan](PLAN.md) · [Per-channel and cohort results](results.json) · [Interval audit](../0524-whose-voice-overlaps/README.md)

### Selection

Pool the two focal tables. In each recording consider
the longest remaining vocalization first. Keep it unless
it conflicts with one already kept, regardless of bird.
A conflict means a gap of less than 20 ms, including
overlap. Round boundaries to milliseconds, break ties by
onset and ID. This is a retrospective reconstruction.

| Order or change | True exclusions | False exclusions |
|---|---:|---:|
| Longest first | 3,346 | 11 |
| Earliest first | 1,980 | 1,003 |
| Shortest first | 295 | 2,566 |
| Require another bird | 3,223 | 13 |
| No padding | 2,891 | 20 |
| 5 ms on each side | 3,047 | 14 |
| 20 ms on each side | 3,275 | 2,558 |
| Include touching edges | 3,352 | 77 |
| Keep fractional milliseconds | 3,350 | 36 |

For groups A, B and C the planned rule identified
1,829/2,084, 1,491/1,667 and 26/33 exclusions respectively.
Precision was at least 99.5% in each group. Sensitivities
of 87.8% and 89.4% in the two larger groups were both
below 90%. The actual implementation remains unknown.

### What this does to a behavioral statistic

Among consecutive marked starts in the same file at a
strictly positive separation up to one second, how often
does the name change? Include both overlapping and
non-overlapping starts. This describes the annotations.

| Group | All focal rows | Only the retained rows |
|---|---:|---:|
| A | 4,033/13,192 (30.6%) | 2,230/11,077 (20.1%) |
| B | 2,845/10,167 (28.0%) | 1,283/8,482 (15.1%) |
| C | 133/3,431 (3.9%) | 99/3,400 (2.9%) |

In group B the median duration for the second channel
moves from 166 to 177 ms and the omitted median is
78 ms. The first channel loses 460 of 2,525 marks while
the second loses 292 of 4,881. The counts differ in
what they describe, including the fraction of long
sounds, the birds represented and the amount of overlap.
Neither table captures all activity. These calculations
cannot establish intentional replies or age differences.

Run `python run.py` using the 0524 software and inputs.

**What changed.** Do not estimate switching from the
main table alone. Include overlapping vocalizations for
timing questions and separate starts during another
bird's sound from starts after it ends.
