# 0445 · Can a fixed measure of voice identify an unfamiliar bird?

Consider a microphone that has heard two birds, each just once.
Which one does a later sound resemble? A classifier trained on
many recordings of each bird may be impractical. There is a
stronger test than distinguishing two known individuals. Learn a
way to compare sounds in one species, freeze it and try it on
other species without any identity training there.

## Design before measuring the crow contrasts

* Use the captive rook calls in 0343 to estimate a voice
  comparison. Do not supply the sexes, identities or colony of
  any target bird to that model. Train only on comparisons
  from different dates **within** each captive colony. Use
  same-sex competitors present on the same reference date.
  No file duration, clock, level or location. A separate model
  may use these nuisance cues as a check.
* Use the absolute differences within the two 0343 feature
  blocks, centered and scaled using the captive rooks, with a
  separate scale per feature. Regularized linear model on
  the difference between the matching and nonmatching
  distances, mirrored examples and no intercept. Equal weight
  for focal identities. Compare the untrained sum of the two
  standardized distances as well as using one feature block.
  Choose the regularization strength only using transfer from
  captive colony A to B and B to A. Check that a test comparison
  never includes an identical waveform twice.
* Freeze and test on 0444, with a **single** reference clip of
  each of two birds from one day and a single query clip from
  a later date. Use all combinations, half credit for ties.
  Same sex and territory in the juvenile begging set is the
  main comparison. Show adult ordinary calls, sex alone and
  territory alone too. Equal weight to each reference caller
  alternative, then date pair, bird and territory. Seek ≥65%
  over all four juvenile territories, with at least three above
  half, and a better score than measuring the same distances
  on the quieter excerpts. This small set can only suggest
  whether to carry an approach forward.
* Check harmonic contact calls of the six jackdaws in 0430,
  earlier to later recording group, all male. Test wild nesting
  rooks in 0442 using real dates and also within tree. The
  jackdaw and smaller wild colony results for their original
  classifiers are known. The large wild colony has not been
  processed. No training or tuning on the target archives.
* Compare with duration and simple time-independent distances.
  Cross-colony transfer, cross-species transfer and use of a
  pretrained embedding are distinct issues. Observer selection
  and microphone artifacts remain possible. This is a limited
  closed choice with known sound boundaries and an asserted
  match to one of the two birds.
