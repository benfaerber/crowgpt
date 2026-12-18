# 0358 · Can both rooks be identified on unheard days?

Given a marked two-bird interval, **41 of 62** sets of names were
right. The top quarter by confidence got **16 of 16**. That is
encouraging, but **neither primary criterion passed**. On continuous
recordings there are many proposed exchanges that cannot be checked.
On marked overlaps the advantage over training on one voice at a time
shrinks on new dates.

[Plan](PLAN.md) · [Results](results.json) · [Continuous scores](continuous.json)
· [Coverage audit](audit.json) · [Interactive examples](../0359-social-notebook/)

## What was held out?

Every recording on the ten dates outside the development calendar,
11 files totaling 17.22 hours. Seven dates belong to colony A and
three to B. Four microphones in nine files, six in two. All models
use previous training material. We knew the birds, their relationships,
the annotations and sample sizes before running on these recordings.
The written records contributed to 0340. This tests unfamiliar audio of
familiar birds. The same observer and recording setup still matter.

## Find and name a change in caller

Input is the full stream, no onset hints. The original detector found
1,331 of 1,828 named non-song calls in 4,606 proposals. First compare
the 0357 screen at the fixed .5 cutoff to the reference for changes
within one second. The count of known changes includes those missed
by the detector.

| Colony | Known changes | Detected both | Flagged | Confirmed both names | Confirmed / flagged | Recall |
|---|---:|---:|---:|---:|---:|---:|
| A | 204 | 98 | 122 | 24 | 19.7% | 11.8% |
| B | 51 | 13 | 14 | 7 | 50.0% | 13.7% |
| Both | 255 | 111 | 136 | 31 | 22.8% | 12.2% |

Both names were correct on 31 of the 34 flagged changes that could
be linked to two different known birds. Three more flags were a
single bird twice. Of 24 purported mate changes, six were confirmed
of 60 known. The day bootstrap interval is 15.4–69.0% for the main
confirmation fraction and 6.1–18.9% for recall. Keep the original
denominator of 136. Development had 166 of 291 confirmed. The
precision target was over 50%, the recall target at least 5%.
The within-day top tenth gave 36 of 131 and the product threshold
9 of 52. Of six off-target flags involving group marks, three
could be checked by the strict rule in 0363. Both names were
consistent in all three, without establishing the order.

**Post-score coverage audit.** One recording had 12 intervals marked
`Ignore` spanning 7,994 of its 9,806 seconds. Both proposals of
**90 flags** fell on unreviewed material. Treating all 90 as either
wrong or right gives 22.8–89.0% consistency with the reference
if the remaining judgments stand. Among just the other flags, 31 of
46 (67.4%) were confirmed. Excluding the whole file gives 17 of
28 (60.7%). The reviewed subset is highly selected and the full
recording score remains unresolved. A high-confidence prediction
cannot fill a gap in the reference.

The separate 0356 graph ranked a documented mate above a rival of
the same sex 71.6% of the time (relabeling p = .00262). Six of 16
partnered birds had a mate first among all candidates. Only 44 of
380 proposed links were exact changes. In A the rank from the
remaining links was 72.3% versus 48.0% using only confirmed ones.
The other links include unreviewed time. A successful graph test
cannot establish the identity of two birds at a particular moment.

## Given an annotated two-bird interval

Keep the 0361 time and margin limits and name two participants
without using any relationship data. A mark can span multiple calls.
All 62 clips contain birds represented in training. Nine dates had at
least one eligible clip. Of the 62, the mixture model got one or
more names right on 61, both right on 41 and both right on 7 of 13
mate clips. All 13 of those were in A.

| Input and training | A, 48 | B, 14 | Exact of 62 | Equal dates |
|---|---:|---:|---:|---:|
| Broad single-call classifier | 13 | 9 | 22 | 36.0% |
| Same network, one voice | 18 | 13 | 31 | 55.1% |
| Same network, simulated overlap | 28 | 13 | 41 | 59.9% |
| Within-date exchange of name sets | | | | 24.6% |

The primary gain over the single-voice network is **4.8 points**
(95% paired date bootstrap −3.7 to +15.0), below the five-point
target. B tied. The gain over the broad classifier is 24.0 points
(+11.5 to +36.6). Intact sets shuffled within date rarely did as well
as mixtures (p = .00005). With a shared name and the two alternative
voices supplied, matching the two clips worked in 96.7% of comparisons
in A and 100% in B, averaging over focal birds. There were only 8
comparisons in B.

**Top quarter.** Sort by the second-highest model output within each
colony, rounding the number of clips up. This was specified before
scoring. All 12 in A and all four in B were exact. These 16 clips
span six dates, 11 pairs, and 14 birds. Seven clips came from one
date. The single-voice network got 10 of those same 16 right. The
mixture model got 25 of the remaining 46. In development the top
quarter was 69 of 96. Neither result supplies a guaranteed operating
threshold on a new file. The observer supplied timing and group size.

## Reproduce

Keep the additional audio and manifest separate from the original
cache. Use the local model checkpoints from 0356 and 0362, the
embeddings from 0343 and the screen training outputs from 0357.
The detector uses every channel, the event measurement code the
first four. Each network averages the four original models.
The initial stage verifies sizes, archive checksums, SHA-256 and
calendar separation. No fallback decoder was needed.

```sh
d=experiments/0358-unheard-dates
p=pipelines/representation/.venv-birdnet/bin/python
t=crowgpt/.venv/bin/python
"$t" -m pytest -q "$d"
"$t" "$d/detect.py"
"$p" "$d/measurements.py"
"$t" "$d/overlap.py"
"$p" "$d/run.py"
"$p" "$d/scope_audit.py"
```

**What changed.** Confidence on marked groups is useful for choosing
examples to review. Do not assign two names automatically in a field
stream. Include the count of unreviewed intervals beside every
continuous score, and keep primary comparisons on the initial
denominator. Further use of these dates for model selection will
require different test material.
