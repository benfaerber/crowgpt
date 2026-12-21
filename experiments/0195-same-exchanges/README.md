# 0195 · Seven order errors corrected on the same clips

[Plan](PLAN.md) · [Results](results.json) · [Listen to all 28](http://127.0.0.1:8180/) · [Reproduce](../0180-unseen-named-calls/README.md)

Re-run [0140](../0140-who-answered/README.md) and
[0187](../0187-quiet-partner/README.md) using the same 201 training
solos with all 22 evaluation dates withheld. Compare on the 25 clips
from 21 dates that both methods can score.

| On identical files | Earlier | New | Fixed | Lost |
|---|---:|---:|---:|---:|
| Relative caller order | 16 | 23 | 7 | 0 |
| Both independent names | 8 | 16 | 10 | 2 |

Give each date equal weight. The gain in order was 28.6 percentage
points (95% date weighting range 11.6–49.1). Exact two-sided sign
swaps of the paired daily differences gave 0.031 for order and 0.074
for both names. These are descriptive checks. This is a small set
used during method development, with many hypotheses tested and no
correction for selection.

The new method also scored two additional files and got one right,
for 24 correct, three reversed and one missed overall. On solo controls
the old method predicted three switches in 36 recordings, the new one
six in 35 scorable recordings. Only the endpoints are classified.
The method assumes two different callers when ordering the endpoints.

Replacing only the acoustic descriptor and model while retaining the
old event selection gave 16/25. Replacing both the event filter and
voice classifier with models trained on other named birds gave 21/27
orders and 12/27 pairs of independent names. Sex is informative, and
the small difference from 24/27 cannot establish individual recognition.

**What changed.** Keep local peak detection for candidate review. Retain an explicit option to miss a clip or give both windows the same name. No automatic name assignment in the field.
