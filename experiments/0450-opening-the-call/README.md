# 0450 · How much of a voice is there at the start?

**The jackdaw result did not carry to wild rook nests.**
The first 75 ms of a call picked the right reference
in 57.7% of comparisons in colony A and 56.6% in B.
The target was 65% in both. Received level alone scored
58.4% and 74.5%. We do not have a reliable short sample
for identifying these birds irrespective of location.

[Plan](PLAN.md) · [A](results_a.json) · [B](results_b.json)
· [American crows](results_crow.json) ·
[Training](../0445-follow-the-voice/) ·
[Jackdaws](../0446-same-length-voices/)

## One later call, two examples on a single earlier date

Use the same combination of absolute spectral differences
and differences between pretrained embeddings that was
learned on two other captive rook colonies. The earlier
pair has one correct reference and one rival. Match their
full durations within 5 ms, without using the query duration
for selection. Compare the first 3,600 samples on each of the
three clips. The loudest channel in the call band is chosen
on each **whole** clip. Check each fixed microphone too.

Use all combinations. Split ties. Average over combinations
for the same rival, rivals for a given nest and date pair,
date pairs per nest and finally nests. The two colonies
are reported separately throughout.

| Support | A | B |
|---|---:|---:|
| Distinct eligible nests | 21 of 21 | 9 of 9 |
| Nest and date pair combinations | 57 of 60 | 9 of 9 |
| Rival comparisons with matching examples | 222 of 419 | 57 of 108 |
| Distinct queries | 447 | 92 |
| Triples, reusing queries and references | 13,745 | 2,270 |
| Range omitting one focal nest | 56.0–60.1% | 52.9–60.8% |

| Distance | A | B |
|---|---:|---:|
| First 75 ms | 57.7% | 56.6% |
| Same excerpt, untrained weights | 58.0% | 57.4% |
| Middle | 57.3% | 60.6% |
| Last | 57.5% | 54.2% |
| Entire | 61.8% | 59.0% |
| Entire, untrained weights | 60.6% | 62.3% |
| First, microphone 1 | 57.2% | 53.6% |
| First, microphone 2 | 62.0% | 58.1% |
| Duration | 48.5% | 48.6% |
| Level | 58.4% | 74.5% |

Require an unmarked 75 ms ending 100 ms before onset on all
three clips. Among 12,972 and 2,194 triples, the opening gave
57.4% vs 53.0% background in A and 56.5% vs 48.4% in B.
All 993 and 303 calls were long enough. The pre-onset check
retained 978 and 300. See [A](audio_a.json) and [B](audio_b.json)
for hash and boundary checks.

## What does matching change?

| Reference duration tolerance | A first | B first |
|---|---:|---:|
| 1 ms | 56.4% | 52.0% |
| 5 ms | 57.7% | 56.6% |
| 20 ms | 57.8% | 58.1% |
| Unrestricted | 57.2% | 60.4% |

Requiring the same recording within date as well as a 5 ms
match gave 56.5% over 20 nests in A and left B unchanged.
Further restricting the two reference calls to one minute
apart left one nest in A and none in B. Requiring a rival
in the same tree instead gave 51.4% over 14 nests in A and
no comparisons in B. Without the length restriction, the
same-tree test gave 52.1% and 62.3% over 18 and three nests.

For a reference distribution give half credit to each missing
rival. Reassign whole identities within date, using the same
assignment every time a date is used. The first-75-ms scores
become 52.4% in A and 56.7% in B. Of 20,000 assignments,
including the observation, 1,906 and 48 respectively scored
at least as high. For level alone it was 1,140 and four.
Restricting both the competition and the shuffles to within
tree, the scores were 49.6% and 50.0%, tails .544 and .673.
The latter has no eligible matched rival in the actual data.

## How many American crow trials are possible?

Use the first detected interval per file, including the
15 ms frame offset, rather than a hand-marked start. Require
that the count agree with the file label. Within territory
and sex, even with [182 juvenile and 156 adult excerpts](audio_crow.json),
5 ms matching on a 10 ms detection grid left just **12 triples
for two juveniles** and none for adults. The first 75 ms gave
53.1% where the pre-onset control gave 75.0%.

| Without duration matching | Birds | Triples | First, equal birds | First, equal territories | Whole interval, equal birds |
|---|---:|---:|---:|---:|---:|
| Juveniles | 3 | 538 | 50.5% | 49.8% | 54.4% |
| Adults | 6 | 330 | 59.3% | 61.1% | 47.6% |
| Juveniles, any detected count | 7 | 1,082 | 54.2% | 53.1% | 51.4% |
| Adults, any detected count | 6 | 389 | 57.8% | 60.0% | 47.3% |

The control patches often scored as well as the opening.
Using adult matching-count clips that had a nonoverlapping
quiet patch, opening and quiet gave 65.2% and 66.9%.
A start from a detector may include background, a partial
sound or the wrong individual.

Run `python first_excerpt.py` then `python run.py` after
0442, 0444 and 0445. Use the representation environment.

**What changed.** Keep the longer call and both location and
background controls. The evidence for recognizing a jackdaw
from 75 ms does not justify assuming that a short opening
will identify other corvids.
