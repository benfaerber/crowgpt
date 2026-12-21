# 0240 · Does the sound anticipate bill contact?

**No convincing forecast.** One planned contrast looks positive,
but the score fails on the behavior it was intended to measure
and the effect weakens under direct checks.
[Plan](PLAN.md) · [Results](results.json) ·
[Video test](../0239-voice-and-gesture/README.md)

## Two comparisons

1. Compare centers 0.55–1.05 seconds before contact to centers
   within 0.20 seconds of it. Require at least two windows per phase
   and no earlier contact within 1.5 seconds. There are 43 eligible
   points across 20 clips and 17 uploader groups. The 0237 score
   fell in 13/17 groups by a mean of 1.58 score units. The one-sided
   uploader sign-flip p after Holm correction is .0116. But the mean
   rank is just .571, interval .491–.641. Requiring the approach
   centers to fall during the display leaves 32 points and reverses
   the mean difference to −1.07. The 0110 rank is .487 before this
   restriction. Level tends to increase at contact.
2. Compare the first 450 ms of a display followed by contact
   0.75–2.25 seconds after onset with the first 450 ms of a display
   without such contact. Omit recent and very early contacts. Compare
   within the same shot. Among 17 positive and 29 comparison starts
   across 13 clips, 0237 scored higher in three of ten uploader groups.
   Mean rank .354, adjusted p .484. The stricter coverage and length
   checks leave just six and four groups. In the full comparison
   0110 also ranks in the opposite direction (.295), as does level
   (.352). These were one-sided tests for an increase.

Each point is a manually placed approximate landmark on a sequence
of still frames, sometimes in the middle of an interaction. The
450 ms windows centered near it can contain both approach and
contact. Only the second test attempts a forecast. Contact can occur
outside a marked display and can be missed. Display length, distance,
other callers and the approach of the second bird can all affect sound.
Lower sound levels after contact could be caused by physical overlap.

The [feature audit](../0242-sound-beyond-level/README.md) found an
unstable component of 0237. Removing it reduces the first mean
contrast to +0.24 and ten of 17 positive groups. The raw result
is retained in full.

**What changed.** Do not build a prediction of receiving food.
In additional clips, check whether softer starts precede contact
and whether the other bird is already preparing to make contact.
