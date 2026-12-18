# 0482 · An acoustic yardstick

**The two contact calls DC and Te are easy to separate physically
in these examples.** A binary linear classifier holding out whole
vocalizers got **97.1% balanced accuracy** on this pair. Both
sounds sit closer together in the listeners' choice map than
might be expected from that score. This pairing is a useful
candidate for a direct behavioral comparison.

[Plan](PLAN.md) · [analysis](sound_pairs.py) · [numbers](results.json).
Run `python run.py` with [0481](../0481-subtracting-the-calendar)
available. Use the first 40 spectrogram components from
[0473](../0473-the-first-held-out-bird) for 7,943 examples.
The component basis is shared. Folds exclude the test vocalizer
from discrimination training. This measures separation on the
acoustic collection, which differs from the playback set.

## All six within-family pairs

Each binary problem has its own decision boundary and equal priors.
The final score weights the two recalls equally. The last column is
the separate, symmetric log odds distance in 0481 after subtracting
estimated effects of past assignments. Lower values in either
column mean more similar.

| Types | Linear balanced accuracy | Choice distance in bits |
|---|---:|---:|
| DC and LT | 84.2% | 1.57 |
| DC and Te | 97.1% | 1.60 |
| LT and Te | 97.1% | 2.23 |
| Tu and Th | 67.2% | 0.48 |
| Ag and Di | 69.3% | 0.98 |
| Wh and Ne | 77.7% | 1.17 |

Across all 55 problems the mean is 82.1% within families and
92.2% across families. The binary ranking agrees well with
the corrected 11-way linear confusion distances (Spearman
0.90) and less with adjusted choices (0.45).

## How well can the families be recovered?

Rank score is the share of 6 × 49 comparisons in which a related
pair is closer than an unrelated pair, splitting ties. The last
column counts assignments at least as good among 1,260 partitions
with singleton types held fixed. It describes the ordering in this
collection. The six related pairs share call types and listeners.

| Distance | Rank score | Maps as good |
|---|---:|---:|
| Binary linear | 74.1% | 34 |
| Equal vocalizer weight within type | 75.9% | 25 |
| Nearest example | 66.3% | 71 |
| Gaussian similarity, half / median / twice | 63.9 / 58.2 / 56.5% | 87 / 217 / 248 |
| Centroid distance | 58.2% | 292 |
| 11-way corrected linear | 75.2% | 18 |
| 11-way forest | 73.1% | 28 |
| Supplied acoustic features, linear / forest | 78.6 / 78.2% | 23 / 16 |
| Choices | 89.5% | 5 |
| Choices with history adjustment | 85.4% | 12 |

The supplied 11-way alternatives use stored confusions as provided.
The acoustic feature tables have 8,136 observations. See the results
for all speaker weightings. The best acoustic score is a descriptive
maximum over several models.

## What changed

A binary acoustic comparison gives a concrete next test. Compare
DC and Te in each direction with unrelated sounds **by the same
caller**, checking for prior assignments. The gap in overall rank
scores leaves open better acoustic models, different stimuli and
different perceptual weighting by birds. It cannot establish what
a bird understands.
