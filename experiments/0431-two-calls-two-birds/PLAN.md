# 0431 · Does the relative evidence for identity survive a change of call?

**Exploratory follow-up.** In 0430 the same classifier often
picked a single wrong identity for all noisy callers. It could
still match four known bundles one to one when the four candidates
were known. We have seen these data. This asks how much of that
result survives with two single calls, and whether it is a simple
consequence of call length.

* Freeze the **eight-way** T6 + T7 harmonic classifier from
  0430. No refitting to improve noisy-call results. Each test
  item in the primary comparison is one noisy T5 call from each
  of two known but different reference birds. For labels i, j,
  assign i to the call with the higher log probability ratio i/j.
  This cancels any constant shift in log odds. Score both
  assignments together as one decision. Ties count half.
* Score every combination, averaging first within each of the
  six unordered bird pairs and then equally across pairs. Also
  give rankings over the 24 ways of assigning the four **whole**
  test identities. Compare to 0.5, seek ≥0.75 and the true
  assignment alone at the top. Show how each pair contributes,
  results without the singleton bird, and sensitivity to retaining
  only comparisons with durations within 5 ms, 10 ms, or 20 ms.
  Keep the same frozen classifier. There are only four independent
  identities at most. The comparisons overlap extensively.
* Secondary. Compare this with one-call choices between the
  same candidate identities. Give the corresponding results for
  harmonic T5 tests from these birds, noisy tests with harmonic
  T5 references, the other input blocks from 0430, and the
  harmonic T5 to T6 baseline. Show the exact null for the latter
  too. For comparison, redo bundle assignment by adding mean
  log probabilities, where common shifts in log odds also cancel.
* A correct assignment with the two identities supplied would
  be evidence of a cue for distinguishing these callers under
  this test. It cannot identify unknown callers or establish
  how birds recognize one another. The rule needs an independent
  check in unrelated calls.
