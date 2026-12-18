# 0392 · The shared timing is in the spacing between click groups

**Taking out the click groups themselves leaves almost the whole
effect.** On the same 456 nearby starts as [0390](../0390-phase-errors/),
the advantage for periods compared in their actual order is 102 ms.
For the gaps from each whale's **last click** to that whale's
**next first click** the advantage is 98 ms. Changes in the lengths
of the click groups alone give −4 ms.

[Plan](PLAN.md) · [Results](results.json) · [Steady-clock tests](../0391-steady-clock/)

## Keep the same moments

Compare successive periods on one whale's clock with the periods of
a second whale. Subtract the average mismatch when paired in order
from the average mismatch after exchanging earlier and later on
one whale. Take absolute differences before averaging, first within
bout and then equally by date. “Silence” means the other whale,
or another animal altogether, may still be calling. No measured gap
within a voice was negative.

| Which times are compared? | Pairs | Gain | 95% date interval |
|---|---:|---:|---:|
| Start to start, 0390 | 456 | 102 ms | +39 to +175 |
| End to next start | 456 | 98 | +35 to +170 |
| Duration of click groups themselves | 456 | −4 | −16 to +4 |
| End to end | 456 | 81 | +22 to +150 |
| Midpoint to midpoint | 456 | 92 | +31 to +161 |
| Start to start when counts stay fixed within each whale | 327 | 65 | +14 to +122 |

The click count restriction concerns the coda at the anchor and the
one before it. Absolute differences mean that these gains do not
add up. The additional date has nine opportunities, +125 ms on gaps
and −7 ms on durations.

## Keep surrounding starts close in every comparison

The choice of which exchanges get timed may favor those with repeated
close starts. Hold the middle starts fixed. Require the preceding
and following starts to stay within a second across the two animals
even if the two periods of either or both whales trade places. This
screen is unchanged by the swap. It deliberately restricts the size
of timing differences. **209 pairs in 62 bouts** on all 13 dates
meet that condition. They give +44 ms (date interval +10 to +84 ms).
At 1.5 s the gain is +77 ms in 308 pairs. At 2 s it is +107 ms in
345. The anchor tolerance remains one second. The extra date gives
four eligible comparisons at 1 s and +38 ms.

Both follow-ups pass the [specified](PLAN.md) date tests, with Holm
p = .0083 for silent gaps and .0156 for compatible neighbors. These
p-values assume independent dates with symmetric scores under the
null. They cover two checks on previously analyzed data. This is
not independent replication. An observer could favor closer
synchrony even within one second. Shared changes in surfacing,
activity or movement could affect both whales.

Run `run.py` after 0390 using the same two tables. The script checks
the initial sample and additional date against the previous count
and gain. Tests verify the screen against every choice of ordering.

**What changed.** Focus on time between codas for this question.
Calling the result imitation of click patterns would overstate it.
Any playback test of this timing effect would need to manipulate
pauses separately from the click groups.
