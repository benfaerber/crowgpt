# 0181 · How much of the voice signal follows sex?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Train on 237 original recordings of Necklace and Half Dome. Apply the
same spectrum score to 203 recordings of 12 other named hooded crows.
Balanced accuracy for observer sex was 67.3%, AUC 0.744. Giving each
bird equal weight instead gave 61.4%. Reversing the transfer gave
69.1% balanced accuracy on the familiar pair's 353 solo recordings.

For the other birds, grouping by site, device and date gave nine
female–male pairs covering 18 pair-date cells. The average ranking
score was 72.2% versus 57.4% for quiet audio. Matching on site,
device and count instead leaves date differences. The same files
contribute repeatedly, and dates may overlap training in this study.

**What changed.** Some separation transfers by sex. Compare the two training strategies with identical date exclusions in 0184.
