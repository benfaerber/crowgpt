# 0466 · Does a handful of sounds help when we don't know which belong together?

In 0443, the median of maximum probabilities over all of
today's calls per nest gave 76% in A and 67% in B when
comparing returning to new nests. Scoring the first marked
call of the day alone gave 53% and 67%. The median used
later calls and observer identities to group the calls.
Here we have seen both of those results before choosing a
test. We have not grouped by time for this comparison.

* Keep 0443's first marked call per nest and date for
  **evaluation**. Obtain predictions at *every* mark on
  query days without access to names, including 473 marks
  with no known identity across the collection. Train on
  all known calls from earlier days only. Keep the same
  model and all 19 recordings. All boundaries including
  unassigned examples are still supplied by the study.
* Take up to five consecutive events starting with each
  mark. Stop at a gap of >2 s between starts, a file
  boundary, or a total start span above 6 s. Use the
  median of maximum probabilities to decide if the first
  call was from a returning nest. Compare to the first
  call without averaging. For identification, use the
  highest mean probability among classes. At .5 report
  all errors as in 0443. Report purity where names known,
  unknown fractions, coverage and errors on all the other
  named calls too.
* Seek ≥65% across sites and ≥60% at both, improvement
  on 0443's first-call rule, and p ≤.05 on the primary
  ordering with 19,999 same-day permutations as in 0443.
  Include first-call and paired-gain permutation results,
  splitting ties. Show a second method using maximum of
  mean probabilities as confidence. Compare three calls,
  ten, 500 ms and 5 s per gap, and allowing consecutive
  marks regardless of gap up to five in the recording.
  Keep the maximum span equal to three times the allowed
  gap for all capped versions.
* Controls. Use the number of calls available, elapsed
  time, duration alone, level and channel, unmarked
  background, or other calls from the same day in shuffled
  order. Compute mean and median on the same five-event
  groups. Compare to using up to five true same-nest calls
  that day with no intervening limit as an informed check.
  We only have two sites and one query day in B. Reusing
  the same tests and qualitative patterns from 0443
  precludes an independent replication.
