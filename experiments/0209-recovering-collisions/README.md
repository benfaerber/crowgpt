# 0209 · Can the detector recover a call that collides?

**For 1,524 starts within 100 ms of an opposite start, recall rose
from 9.1% to 81.4%.** This is a result about measuring known overlaps.
It does not resolve how many birds were active in an arbitrary field file.

[Hear a recovered call](http://127.0.0.1:8201/#early) ·
[Check a miss](http://127.0.0.1:8201/#miss)

All methods used the same 114 held-out files from 42 contributors,
with six controlled offsets each. Correct means within 100 ms of the
input estimate in the right stream. The blind method is allowed its
more favorable assignment of two directions. Subsequent methods use
acoustic examples from the recording, an important information advantage.

| Method | All recall | Precision | Collision recall | Entire pair correct | Middle half of intervals |
|---|---:|---:|---:|---:|---:|
| Original blind | 19.0% | 93.6% | 9.1% | 31/684 | 79.9% |
| Original mask with exact exemplars | 74.1% | 91.0% | 49.3% | 107/684 | 76.9% |
| Loose mask with exact exemplars | 83.5% | 86.8% | 84.7% | 180/684 | 42.2% |
| Classifier with exact exemplars | 90.6% | 91.7% | 88.3% | 322/684 | 53.2% |
| Classifier with outside exemplars | 83.8% | 92.0% | 81.4% | 230/684 | 50.7% |

The classifier using a different part of the recording recovered
81.0% of all 5,910 starts even with a 50 ms tolerance. Among those
found within 100 ms, mean absolute error was 13 ms. The input
midpoint fraction was 50.5%. Recall rose versus blind detection
for all 42 contributors. Compared with the original mask supplied
with exact examples, the mean contributor improvement was 8.9 points
(95% weighted interval 3.4–13.4). Measure event rates separately
from contributor-weighted changes.

Run `run.py` after 0206–0208, using the BirdNET Python.
[Design](PLAN.md) · [Detailed results, including development](results.json)

**What changed.** The previously hidden collision is measurable on
many controlled examples. Check whether the remaining errors selectively
hide continuations or create them at true endings.
