# 0446 · Is there a voice cue besides length?

0445 scored 67.9% for one query and one reference from each
of two jackdaws. Length alone scored 69.8%. We know from 0430
that fixed excerpts from the start or end of each clip can
help a classifier fitted to these six individuals. Here test
the **frozen comparison** learned from another species. The
whole exercise follows knowledge of those results.

* Compare the T5 and T6 harmonic calls of the same six birds.
  Take only the first 75 ms of all three calls. Retain pairs
  of reference clips within 5 ms of each other in original
  length. No restriction on query lengths. This ensures the
  availability of a comparison does not depend on the test
  label. Seek 60% or more and an inclusive one-sided p ≤.05
  under all 720 assignments of test groups to reference groups.
* Average over query and reference clip combinations, then
  equally over eligible rival birds and equally over focal
  birds. Return half for a missing focal bird. Report the
  support and vary reference tolerance from 1 to 20 ms. Also
  show last 75 ms, whole calls, original duration, amplitude,
  frequencies below 250 Hz and the untrained two-block measure.
  Equal length does not make the same parts of calls equally
  audible or remove information about the pace of a call.
* Check pairs that match in the filename form code too, and
  the reverse direction. Separately report the much harder
  comparison between harmonic reference calls from T6 and T7
  and noisy queries in T5 by the same four birds. Treat these
  as diagnostics. Different recording groups need not be
  different days. With no randomized movement of the birds,
  position, microphone and call selection can affect all tests.
