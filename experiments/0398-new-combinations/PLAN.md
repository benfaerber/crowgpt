# 0398 · Does the model recognize unfamiliar groups?

The mixture-trained listener got 24 of 50 exact triples and all
of the 16 most confident marked pairs on the additional calendar.
It learned from individual calls and artificial mixtures of up to
two, with no real labeled groups in training. Individual birds
are familiar. Synthetic pairings of these birds may be familiar too.

Audit those successes without changing the model. Among all 0373
marks, was the exact set ever observed on a development date? Was
the set ever part of a larger mark? For a pair, did the birds ever
share *any* development group, irrespective of group size? Check
the 0358 confidence subset against the same definitions. These
comparisons say nothing about unobserved meetings or those outside
our samples. Keep the 0373 minimum of 80 ms throughout.

For **triples never seen together** in a development group, measure
exact top-three name recovery, equal dates and pooled. Shuffle intact
new triples within the same date, and report the 19,999-draw upper
tail, the expected exact score, the gain and the number of dates
with more than one possible answer set. Give each distinct triple
equal weight separately and compare single-voice training. Include
the outcomes on every other group size and all familiar groups. If
too few sets survive, report the shortfall. This is a diagnostic,
chosen after seeing the overall result.
