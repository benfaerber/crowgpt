# 0225 · Can we recognize the final pulse?

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

In development data the final gap often shortened, and pulses sometimes
lost energy at higher frequencies. Fit a regularized linear comparison
on 26 recordings. A pulse can use its previous gaps and sound through
23 ms after its peak. Compare the last and penultimate scores in a
selected train, giving equal weight to dates or contributors.

| Evaluation | Trains | Final ranked higher | Holm p |
|---|---:|---:|---:|
| Reserved Hooded Crow | 41 | 68.7% | 0.064 |
| Labeled American Crow | 37 | 50.0% | 1.000 |
| Additional clear recordings | 55 | 43.3% | 1.000 |

The proposed transferable marker failed. Timing alone reached 67.9%,
44.3% and 38.5%, respectively. The final gap shortened relative to the
recent gaps in one recording group and tended to lengthen in the others.
Reversing the entire signal yielded 61.6% on Hooded Crows. Repeating one
pulse with realistic level changes gave 25.8% there. The ranking is
sensitive to the edge and level profile. The result against *all*
earlier positions was more encouraging within the Hooded Crow group,
but this was a secondary contrast.

Every comparison uses a complete, already detected train. A reliable
online stopping forecast would also need to find the train and decide
when to stop with no look at the future.

**What changed.** Drop a universal last-pulse rule. Investigate the
opposite terminal patterns in different recording groups.
