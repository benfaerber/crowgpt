# 0169 · Hiding the nearest calls as well

The score remained high in the original matched recordings and failed
to generalize reliably to the fresh material.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

Repeat [0168](../0168-hidden-boundaries/README.md), moving one interval
farther away on each side. Omit onsets k and k+1 and use the intervals
from k−2 to k−1 and k+2 to k+3. Controls now require at least k+3
notes. The set changes, so these estimates cannot establish that hiding
the edge calls improves performance.

| Material | Breaks | Recordists | Paired accuracy and 95% interval |
|---|---:|---:|---:|
| Development | 185 | 56 | 72.6% (64.2–80.4%) |
| Test | 243 | 60 | 75.5% (67.3–83.4%) |
| Common Raven | 87 | 33 | 67.4% (55.8–78.4%) |
| Trailing pulses, test | 580 | 153 | 58.8% (52.7–64.8%) |
| Fresh material, 0170 | 181 | 21 | 45.7% (28.2–63.4%) |

The original test set contains 504 comparisons in 111 files. A
post-break interval alone gave 71.0%. The paired advantage over that
single interval was +4.5 points (−1.8 to +10.7). Scoring candidates
individually by whether they speed up gave 66.3% balanced accuracy.

**What changed.** Treat the high initial estimate as specific to the
selected trains. Do not infer hidden turns from this score.
