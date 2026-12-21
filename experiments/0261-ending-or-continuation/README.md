# 0261 · Is call three the last one?

**Pace helped. The change of pace did not add a reliable gain.**
At the instant of the third onset the elapsed-time forecast was
58.2% correct and adding the latest change gave 59.5%. About
51.0% of the test sequences ended there under our weighting.

[Plan](PLAN.md) · [Results](results.json) · [Training](../0257-first-and-last-notes/README.md)
· [Wild test](../0260-cued-and-natural-timing/README.md)

Train logistic models on 2,269 sequences from 30 identified birds.
Apply the same fitted coefficients to 588 wild sequences, giving
each of 311 recording blocks equal weight. Both datasets were
previously examined for aggregate timing and count. Inputs stop at
the third onset. The call that is starting contributes no duration,
acoustic features or information about time left on the recording.

| Inputs | AUC | Loss in bits | Gain vs elapsed time |
|---|---:|---:|---:|
| Constant training rate | .500 | 1.002 | −.043 |
| Elapsed time and square | .655 | .959 | — |
| Plus second interval minus first | .666 | .954 | +.005 |
| Plus second gap minus first instead | .661 | .961 | −.002 |
| Plus mean width, change and width change | .638 | .996 | −.037 |

The primary gain was .0048 bits per example, with a 95% interval
of −.0059 to .0151 by test block. The planned rule failed.
The expanded model overpredicted endings, averaging 58.3% against
51.0% observed. Forecasts with at least one more call guaranteed
gained just .0001 bits. For the fourth and fifth onsets the changes
were −.0024 and −.0013 bits. In reverse transfer to identified
birds the gain for the third onset was .0055 (−.0333 to .0462).
Training on one captive population at a time cost log score in
both directions of transfer to the other.

Comparing within a wild block at mean interval differences of at
most 50 ms, greater slowing picked out the last call in .654 of
cases (120 comparisons in 43 blocks). At 25 ms the estimate was
.609 with an interval including .5. Within a known bird and file
it was .514 at 50 ms and .461 at 25 ms. Matched examples reuse
observations. The effect depends on the dataset and matching rule.

Run `run.py` after 0256 and 0260. The regression standardizes
each input on the training set only and keeps its intercept fixed
in transfer. Training and test weights give files equal influence
within each bird or block and sequences equal influence within file.

**What changed.** Keep time elapsed as a baseline. Do not add a
live last-call flag on the strength of the average slowdown.
