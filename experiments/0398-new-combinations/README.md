# 0398 · Familiar birds in new combinations

Only **three** additional triple marks named birds who had never
appeared together in a development group, even a larger one.
Neither listener got all three in any of those clips. Each date
offered just one such set, so the planned shuffle cannot distinguish
these scores from chance.

[Audit plan](PLAN.md) · [Counts and controls](results.json)
· [Group recognition](../0373-third-voice/README.md)

## How much of the test was new?

We classified all 177 group marks on the ten additional dates by
whether the **exact roster** also appeared among the 875 development
marks. The last column asks a stricter question. Did all those birds
ever occur within a single development mark of any size? Counts
below that header use the cases where the answer was no.

| Names supplied | Same set in development | New exact set | Never together |
|---|---:|---:|---:|
| 2 | 59/87 | 4/10 | 3/6 |
| 3 | 19/37 | 5/13 | 0/3 |
| 4 | 6/11 | 2/10 | 1/5 |
| 5 | 1/2 | 2/5 | 2/4 |
| 6 | — | 0/2 | 0/2 |

Every entry counts all names correct. The last column is a subset
of the previous column. Use the same 80 ms minimum as 0373. All
birds were familiar to the models. They trained on single calls
and, for one model, synthetic pairs, without access to these
co-occurrence tables, actual labeled groups or the test dates.
Familiar combinations may nevertheless be easier because some
birds are distinctive, more active or habitually recorded together.

All 13 new exact triples were in colony A with one mark per set.
For these, averaging dates equally gave 32.5% versus 22.5% trained
on single voices. Shuffling these sets within date gave 10.25%
expected (19,999 draws, p = .0017). Only three dates allowed the
assignments to vary. Five correct sets had occurred as subsets of
larger group marks.

Of the [16 high-confidence pairs](../0358-unheard-dates/README.md),
14 had a corresponding two-name mark in development. The other two
represent **one** additional pair on two dates. They were also absent
from larger development marks. Identity estimates on those two were
correct with mixture training and incorrect with single-call training.

Run `run.py` in the 0373 analysis environment after both 0373
evaluations. The program checks the old totals before writing scores.

**What changed.** The new-date results support recovering familiar
voices in differently composed groups. Evidence is sparse for birds
never observed together. Keep the number of distinct sets beside
the clip count and avoid a claim of generalization to new colonies.
