# 0475 · Give every map a chance to line up

[0474](../0474-two-maps-one-rule) reproduced the saved analysis,
including 1,681/1,000,000 within-bootstrap random alignments
closer than the observed match after the code had aligned the
maps on their **true labels**. The study uses Procrustes fitting
(translation, scale and orthogonal transformation), then permutes
one set of coordinates with the fitted transformation held fixed.
That tests a different question from whether two *unregistered*
maps have matching geometry. We have not yet scored the refitted
null. The saved alignment score and the family clustering score Q
are different statistics.

* For the two full-data maps, enumerate all 11! assignments.
  Count equal or better fits both ways, keeping the transformation
  and **estimating it anew** on every assignment. Include the
  observed assignment. Repeat with the corrected order from
  [0473](../0473-the-first-held-out-bird), and with corrected order
  and the same shift rule on both maps. Describe whether the
  correspondence survives the fairer comparison at .05.
* Also compare the symmetric original distances directly, by
  Spearman correlation of unique pairs. Shuffle labels together
  for rows and columns, not individual pairs. Enumerate all
  assignments, one-sided. These are sensitivity checks under a
  hypothetical exchangeable labeling. The classes aren't randomly
  generated and include two unusual singletons.
* Repeat the Procrustes correction on all 1,000 × 1,000 draws of
  0474 for comparison to the saved analysis. Independently verify
  the fast formula against a library implementation. Check small
  examples including a rigid transformation and an uninformative
  alignment. Report negative controls and limitations.
