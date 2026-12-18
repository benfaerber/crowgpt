# 0528 · How much can the selection rule explain?

Taking only the longest vocalization in each connected
group **fails**. In 298 of the groups formed from the
two focal tables, the main data retain at least two
marks. The best of the tested alternatives reproduces
3,657 of 3,784 exclusions with zero false exclusions.

[Plan](PLAN.md) · [All variants](results.json) · [Initial comparison](../0527-keeping-one-call/README.md)

### Two marks connected by a third

Take three successive calls. The middle overlaps each
of the others, while the two outside calls are well
apart. Treating the three as a connected component drops
both shorter calls. A greedy algorithm processes calls
longest first, rejecting only those conflicting with
someone already kept. It can keep both outside calls.
The direct rule rejects any call that has a longer
conflicting neighbor, even one that was rejected.

Use a gap of less than 20 ms as a conflict, round
boundaries to integer milliseconds and count calls of
the same bird too. Break duration ties by earlier
onset, then ID. Include either the 37,409 focal calls
or add the 274 marks found only in partner lists.
Always score against the same 37,409 focal labels.

| Rule | Focal hits | Focal false exclusions | Expanded hits | Expanded false exclusions |
|---|---:|---:|---:|---:|
| One per component | 3,461 | 351 | 3,767 | 368 |
| Direct conflict | 3,455 | 71 | 3,762 | 71 |
| Greedy | 3,346 | 11 | 3,649 | 8 |
| Greedy, later onset wins ties | 3,353 | 3 | 3,657 | 0 |

Of 33,597 focal components, the main data contain no row
from 312, one from 32,987, two from 261, three from 35,
five from one and six from one. Greedy selection with
the extra marks and later tie break has the fewest total
errors. It misses 127 exclusions (96.6% sensitivity).
The result is retrospective, the extra marks are selected
through their associations with omitted calls, and some
unobserved candidates may be missing altogether. Several
implementations could lead to similar results.

Run `python run.py` as for 0527. Unit tests include a
chain and different choices on equal length.

**What changed.** Treat the main table as a sample
favoring longer calls in crowded intervals. Preserve
direct overlap links when reconstructing the sequence.
A whole connected component can contain several turns.
