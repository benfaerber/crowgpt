# 0199 · Did the next sound move in time?

The original [0197](../0197-interrupted-runs/README.md) analysis
suggested a delay even when the opener continued. Compare the change
in consecutive A intervals among 148 cases with a continuing comparison
from the same recording. Average within file and across 64 contributors.
The contributors' median difference at onset was **+8 ms**. The mean
was +39 ms with a 95% contributor interval from −6 to +85 ms.

| Timing measurement | Difference in change of interval | 95% interval |
|---|---:|---:|
| Onset | +39 ms | −6 to +85 |
| Center | +74 ms | +24 to +124 |
| Peak | +62 ms | +6 to +117 |
| End | +109 ms | +44 to +175 |

The middle call in each three-call comparison was already 35 ms shorter
in the entry group. The final call differed by only 3 ms. Moving the
measurement point toward the end of a call amplifies changes in duration.
The onset contrast was +88 ms in 62 cases where B extended to within
60 ms of the predicted beat or later, and −14 ms in 86 where it ended
sooner. Tightening the prior pace tolerance from 150 to 80 and then 50 ms
gave +17 and −4 ms. Stricter spatial filtering gave −11 ms. These
comparisons change the selected cases. Survival and visibility are
both conditioned on the eventual outcome.

Run `run.py` with the BirdNET environment after 0197.
[Design](PLAN.md) · [Estimates](results.json)

**What changed.** No defensible general delay. Retain onset as the
primary measure and replay identical A tracks under both timings of B
to measure the error directly.
