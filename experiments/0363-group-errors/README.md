# 0363 · Reading the group notes on apparent mistakes

**All 34 checkable pairs fit the additional notes.** Of the 291
proposals kept in [0357](../0357-audio-confidence/README.md), 125
were wrong by the strict two-call test. Of these 47 touched a group
mark. For 34, the unmatched detections each lay at least halfway inside
one unambiguous two-bird interval at most two seconds long.

[Plan](PLAN.md) · [Results](results.json)

| Which labels the predictions had to fit | Cases | Both fit |
|---|---:|---:|
| One individually named bird and one of two group members | 30 | 30 |
| A member of each of two different groups | 1 | 1 |
| Both members of one shared group | 3 | 3 |

These involved 29 distinct group intervals. There are repeated calls,
groups and nearby clips. Shuffling entire participant lists among
eligible marks of the same size in the same file gave an average of
6.90 complete agreements out of 34. None of 19,999 draws had all 34
(one-sided p = .00005). The pooled comparison passed its plan. A
contributed 30 of 34. In B alone 4 of 4 compared with a mean of 2.47
and p = .115. Permuting within file does not account for local changes
in which birds are nearby.

Allowing any clear group size and duration gives 44/46 agreements
versus 11.4 expected, including five of six cases where both detections
fell inside a single label. The last error among the 47 is unresolved.
Larger groups make a match much easier.

The learner did not see the participant lists. It also did not have to
name both members of a single overlap in 31 of the 34 primary cases.
A group tag tells us who was present in the interval without giving
their order or exact onsets. **The original strict score stays 166/291.**

## Reproduce

Use the frozen listener output, proposals and candidate scores from 0356
and 0357. The parser is shared with 0360.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0363-group-errors
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** Keep separate scores for individually timed changes
and voices present in a group. Counting every sound near an overlap as
an identification failure discards information that can be checked.
