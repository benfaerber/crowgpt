# 0274 · Are there independent context labels?

**Some, with substantial limitations.** In the 224 strict linked
recordings from [0270](../0270-check-clock-alternatives/README.md),
49 had a flight tag and 11 an alarm tag. One of 20 flight recordists
supplied 25 of those recordings. Only seven recordists contributed
an alarm recording. The recorded animal was marked seen in 32 of
the 49 flight recordings. Seeing a bird does not confirm the action
at the instant of a particular call.

[Inventory plan](PLAN.md) · [Results](results.json)

The additional release has 478 Carrion Crow annotation rows across
three collections. A timed region can cover several calls or a sound
in the background. A label can be inferred from the sound. Use
`run.py` with the six local files and their catalog record to verify
all sizes and checksums and recompute the following counts.

| Subset | Rows | Valid times | Flight regions | Begging regions |
|---|---:|---:|---:|---:|
| Focal recordings | 215 | 213 | 11 in 7 files | 12 in 1 file |
| Ambient, dense timing | 13 | 13 | 0 | 0 |
| Ambient, approximate times | 250 | 242 | 36 in 6 files | 0 |

Only 38 of the 89 focal-set originals containing the species
matched local Carrion Crow audio. That subset includes just four
recordings with flight annotations. The ambient labels include
unassigned cases and labels shared across species.

**What changed.** Skip a large download for these labels alone.
Use flight and alarm tags to build a testable contrast. Evaluate
it separately against explicit accounts of what happened. Give
recordists equal influence and keep their recordings together.
