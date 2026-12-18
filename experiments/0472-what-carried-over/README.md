# 0472 · What carried over to unrewarded relatives?

**Inconclusive.** After a reward changed, the rate of waiting
for related types rose by 9.05 points more than for controls.
Seven of ten birds were positive, and 91/1,024 sign patterns
gave at least this large a mean. The difference is compatible
with transfer, but the clean sample is small.

[Plan](PLAN.md) · [individual comparisons](results.json) ·
[analysis](transfer.py). Run `python run.py` with NumPy after
[0469](../0469-decisions-on-the-last-day). The question arose from
[0471](../0471-yesterdays-rule) on these same birds.

## The comparison

Take three consecutive tasks A, B, C with no missing or disputed
days. Compare the same foil types on the **last day of A** and the
**first day of C**. Skip the training on B entirely. A and C have
to be outside B's functional family. The foils must be outside the
families of A and C, have a family with multiple members and have
never been a target so far, even in earlier training logs. Count
any recorded opportunity to earn food as exposure. The training
noise label is outside the eleven call types.

For instance, one bird moved from a contact call to the Th alarm
to a different contact call. We tracked Tu, the other alarm,
against four unrelated calls. In that case the relative increase
in waits was 32.6 points. Other cases went in the opposite direction.

Of 74 consecutive triples with B in a multi-type family, only 23
allowed the full comparison. Use equal weights for types within
group, comparisons within listener and listeners overall.

| Foils | Before B | Last day of B | After B |
|---|---:|---:|---:|
| In B's family | 49.6% | 67.1% | 65.0% |
| Other eligible types | 46.2% | 46.1% | 52.5% |

The before and after columns use 1,042 and 1,117 related trials,
2,330 and 2,415 controls. The middle column can reflect direct
confusion during the task. The comparison of interest uses only
the outer columns.

| Selection | Comparisons | Birds | Change relative to controls | Upper sign tail |
|---|---:|---:|---:|---:|
| All accepted | 23 | 10 | +9.05 points | .089 |
| First logged names | 20 | 10 | +7.94 | .156 |
| Including rejected trials | 23 | 10 | +8.26 | .068 |
| Identical names both days | 5 | 5 | +28.48 | .125 |

Matching filenames uses the first accepted presentation each day,
with only 33 matched relatives and 26 matched controls and one
extreme case. The contrasts for alarms (+29.2 points, three events)
and contact calls (+9.0, seven) look stronger than pair bond (−0.7,
six) or conflict calls (−2.5, seven). These breakdowns are descriptive.

## Could we infer the grouping?

The functional grouping ranked 101st of 1,260 assignments of one
triple and three pairs. Each assignment had its own eligibility
criteria, spanning 7–12 listeners and 14–31 events. The largest
contrast was +21.1 points for an alternative grouping. Choosing
that grouping from these data would overfit. This comparison also
depends on common features of the source recordings, similarity
between calls, individual experience and the training schedule.

## What changed

The large raw difference in [0471](../0471-yesterdays-rule) among
other members of yesterday's family shrinks with controls. Evidence
for persistence of the exact rewarded category remains far stronger
than for transfer to other types after its reward ends.
