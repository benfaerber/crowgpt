# 0373 · Can a listener trained on at most two birds hear a third?

In [0369](../0369-find-two-voices/README.md), many apparent failures
were two valid names from larger groups. Try the frozen [0362](../0362-mixture-listener/README.md)
networks with **no additional training**. A mixture in training held at
most two individually marked bird calls. Can the model identify three
participants, or tell when another participant is present?

We have inspected sample sizes, identities, durations and eligibility,
and seen the two-name and unmarked results. No new model scores have
been computed for these labels. Development has 310 marks with three
or more names, 190 with exactly three. The additional recordings have
80 and 50 respectively. Both use the same birds and observer.

## Sample

Take every non-song group in 0356's 24 files with two or more
strict names under 0360. Use the entire observer-marked time span,
without a margin or length exclusion, except file validity and
minimum 80 ms. A label can cover a sequence of partially overlapping
calls. No claim of three simultaneous voices. Use the loudest of
the first four microphones by 0343's criterion. Apply both networks
from 0362 in the correct held-out date partition without truncation,
using its 24 kHz preprocessing. Average the four sigmoid outputs
per model for 0358's additional audio. Keep that set separate.
Save predictions before evaluating. Never use other birds' names,
their relationships or the day as inputs to the score.

## Two tests

1. **Identify three.** Among all exactly three-name labels, how
   often do the three highest outputs of the mixed model match
   exactly, in any order? Give dates equal weight and compare to
   19,999 shuffles of whole name triples among these records within
   date. Keep dates without label variation. Report the result for
   each colony, the clip-weighted totals, the single-call network,
   at least two correct, overlap margins of 50 ms and recordings
   of 160–2,000 ms with that margin.
2. **Identify an extra voice without supplying its name.** For
   every three-name interval A+B+C and every two-name interval A+B
   in the same file, require a duration ratio no larger than 1.25.
   Supply only the common pair to the rule. Compare the strongest
   score outside A and B for the two intervals. Higher on the
   three-name interval wins and ties count half. Average contrasts
   within each file and common pair, then files per pair, then
   pairs equally. Report a duration-only and an unconditioned
   third-largest-output baseline. Repeated calls can be used by
   several pairs. Test against 19,999 independent signs on the
   score excess, one sign per date, assuming symmetry across days.
   Also report how often the highest scoring outsider in the
   triple was actually C.

For each test use a 95% interval resampling dates within colony
20,000 times, retaining model outputs. Recompute pair weighting
in the second test. Apply Holm correction to the two upper tails.
Require an adjusted probability at most .05, at least six dates,
a positive gain in each colony and a pooled date interval excluding
the reference mean (50% in test two). Also require a gain of
10 points over the reference or more. The additional-recording
check must repeat the direction in each colony. Call an increase
confirmed only if the additional pooled interval also excludes the
reference. Repeated calls or shared dates limit these comparisons.

## Descriptive checks

- Score the highest k names given the group size k for every
  larger label and report the number exactly correct and mean
  fraction of names correct. Compare the single and mixed models.
- Among pairs of triples A+B+C and A+B+D in one file, give the
  model the two candidate outsiders. How often can it order them
  correctly by the difference of the respective scores? Use the
  same weighting by file and common pair. Include the 50 ms
  separation check and ≥5 s between the two marks.
- Report the two tests even if too few events remain in a stratum.
  There is no continuous timing test or source waveform recovery
  here. An observer's list might omit quiet callers.
