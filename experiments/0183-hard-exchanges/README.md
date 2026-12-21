# 0183 · Does the result survive harder exchanges?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Recover all 28 exchanges on 22 dates from 0140. Cross-check the
earlier role assignments. Fit on 201 solos outside all those dates.
Use either the outer thirds of loud events, the first 250 ms at each
0150 mark, or two notes per side for the 13 clearer exchanges.

| Windows | Scored | Order right | Both names right |
|---|---:|---:|---:|
| Automatic, loud events | 25 | 16 | 8 |
| Single marked window | 23 | 20 | 17 |
| Two marked notes per side | 13 | 13 | 9 |
| Windows shifted 300 ms earlier | 16 | 6 | 0 |

In the ten marked exchanges outside the clearer subset, the single
window ranked eight correctly. Training the classifier on other
birds gave 20/23 on the marked material too. The loud-event model
reported a switch in six of 36 same-date solos. The earlier window
can contain other calls, so it is an imperfect negative control.

**What changed.** Improve detection of soft replies before changing the voice features. Retain other-bird transfer as a control.
