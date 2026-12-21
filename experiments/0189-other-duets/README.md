# 0189 · Can we detect duets of other pairs?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Withhold all evaluation dates and train the filter and score on
182 solos of Necklace and Half Dome. Evaluate 29 additional duet
recordings from four other pairs and 179 solos from their members.
The detector found at least two events in all 29 duets and 158 solos.

With site, device and event count matched, 24 duets and 109 solos
gave 438 comparisons. Average ranking was 69.6% for voice-score
variation, 84.2% for level and 87.6% for raw spectrum spread. The
last result has a date-weighted range of 78.6–94.5%. Only three
duets had same-day matches.

In the opposite direction, training on other birds and testing
the 0188 pair gave 60.9% voice ranking versus 74.8% spectrum spread
on 14 matched duets. Changing the training set changes the call
filter, so the retained files differ too.

**What changed.** Follow up on simple changes in sound within a recording. Test whether they identify where the second caller enters.
