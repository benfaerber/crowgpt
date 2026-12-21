# 0221 · What does the rattle classifier respond to?

[Plan](PLAN.md) · [Results](results.json) · [Listen locally](http://127.0.0.1:8228/#timing) · [Reproduction](../0228-hear-the-rattle/README.md)

Keep the same eight central pulse sounds, order, total energy and
first-to-last span. Compare their actual timing to the average of
12 irregular placements with at least 44 ms between starts. Use
42 ms tapered slices, normalize the recordings and give the unchanged
0213 classifier three seconds of audio per trial.

**All 32 reserved dates** favored actual over irregular spacing in the
44 selected files. The mean difference in the model's decision score
was 2.64 (95% interval 2.31–2.97). These are model scores, with zero
at the decision boundary.

| Presentation | Date-average score |
|---|---:|
| Actual gaps | 6.40 |
| Irregular edits | 3.76 |
| Equal gaps with the same total span | 6.55 |
| One pulse repeated at the original times | 7.33 |
| All gaps set to 44 ms | 8.06 |
| Double the observed gaps | −1.17 |
| Slices from a different caw | −0.80 |
| Randomize Fourier phases across the group | −4.19 |

The fixed 44 ms case speeds up by a different amount in each recording.
In separate comparisons, removing the pulses from a natural clip cut
its mean score from 8.71 to −0.18. Only 25 files allowed disjoint
three-second comparisons away from all qualifying trains. The highest
overlapping window beat the highest such comparison on 18 of 19 dates.

**What changed.** Regular spacing and pulse content both influence the
model. Do not use this classifier as a test of slowing, natural tempo
preference or what another bird hears.
