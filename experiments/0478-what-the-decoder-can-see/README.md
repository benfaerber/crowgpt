# 0478 · Can a shortcut explain the calendar?

The **79/119** directed links from
[0477](../0477-the-erased-calendar) reproduced exactly with
a second implementation. Removing every example name ever
eligible for food for that listener still gave **74**.
The frequency of each call type in the tables gave **14**.

[Plan](PLAN.md) · [results](results.json) · [reconstruction](shortcuts.py).
Run `python run.py` in the 0477 environment after 0469 and 0477.
The release and raw data stay local.

## Independent computations on the same archive

Reuse the study calendar and input checksum. Parse the original
starts and derive waiting from correctness and the trial condition,
checking against the response field. Apply the acceptance rules
again by grouping intervals, with integer microsecond boundaries.
All **1,300** off-diagonal cells matched the chronological ledger.
Use a different random relabeling and a second exhaustive search.
On a forward path, add the available bonus to the next task,
halve the outstanding bonuses, and add the new predecessor's
contributions. This depth-first procedure gives exactly the same
winning sequence and score on all 12 original tables.

## Controls

| Information used | Directed links /119 | Pair order /650 | Blank cells | Birds with tied winners |
|---|---:|---:|---:|---:|
| Original | 79 | 523 | 0 | 0 |
| All starts, including rejected trials | 83 | 499 | 0 | 0 |
| Equal trial count within bird | 64 | 503 | 0 | 0 |
| Remove all ever-rewardable names | 74 | 514 | 23 | 0 |
| Names unique to a date | 66 | 468 | 177 | 1 |
| One bit per cell | 60 | 440 | 0 | 2 |
| Counts alone | 14 | 307 | 0 | 0 |
| Other listeners' rates | 9 | 359 | 0 | 0 |
| Interruption latency only | 25 | 399 | 32 | 0 |

Equal counts take the first k accepted examples per cell, using
the smallest cell size for that bird (2–45). The two name checks
use all recorded dates, including training outside the analytic
sample. The unique-date comparison uses the first accepted instance
of a name only. Different names can share constituent recordings.
A bit reports whether the cell exceeds its row mean. Timing uses the
median latency on interrupted trials, omitting waits. Empty entries
are neutral after centering over observed cells. The first winner
in shuffled index order resolves ties. The expected link count for
random orders is 10.9.

## Two records outside the authors' sample

These are **stress tests only**. One bird has a reported injury
during a later task. Using only the six earlier tasks yielded
3/5 links and 13/15 earlier/later pairs. Using the full log
yielded 6/10 and 47/55. The other bird has only three tasks and
gave 2/2 and 3/3, a sequence with just six possible orders.
We used the last available test date per type. Keep these cases
separate from all population-level conclusions.

## What changed

The calendar survives removing rejected-trial selection, balancing
counts and removing names that could ever earn food. Another bird's
typical confusions carry little of the test subject's order. These
checks strengthen the interpretation as listener-specific experience.
They share the same experiment and do not provide independent
replication.
