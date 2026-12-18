# 0484 · Which links to trust

[0477](../0477-the-erased-calendar) recovered 79 of 119 consecutive
transitions, including two whole calendars and one bird with only
two correct links. Can the score **itself** warn us about errors,
without knowing how well a particular listener did? We have seen
the orders, aggregate scores and error counts. We have not yet
ranked individual links by evidence.

1. For each adjacent pair in the fixed winning path, forbid that
   **directed** link. Search again allowing all other orders.
   Confidence is the score lost, in the same units as the original.
   Retain the best alternative in each case. Use no reference
   dates, trial counts, caller names or other listeners to rank.
2. Take the **four highest** per listener (48/119 links), with
   ties broken by earlier position in the inferred calendar.
   Compare hit rate to all remaining links. Also report two per
   listener, each rank, and a single pooled top 48. Within each
   listener with at least one error, how often does a correct link
   outrank a miss? Give ties half, listeners equal weight and
   show the within-bird count distribution expected if success
   labels were uniformly allocated within each path given its
   total successes. Exchangeability is just a reference.
3. Compare the four per listener to ranking the same links by
   the raw or the centered wait rate in that cell. Also check
   the fraction of correct links supported by both the primary
   and immediate-only decoders. No calibration against the answers.

This measures predictive value for this collection. All diagnostics
share the same 12 schedules and the chosen score can miss a whole
subsequence confidently. There is no probability model for the
bird's choices in this test.
