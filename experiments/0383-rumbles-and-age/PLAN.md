# 0383 · Do younger listeners get longer rumbles?

In [0382](../0382-two-callers-two-listeners/PLAN.md) the two callers
agreed on the direction of the duration difference for five out of
five shared listener pairs. Four times the younger listener got the
longer rumble. This could be a small-sample coincidence.

## Exclusion

Use the same 437 records and remove **all eleven callers** whose
durations entered either acoustic comparison in 0382, cross-caller
or repeated. This leaves 335 records. The numbers of eligible
comparisons and consistency of dates of birth have been inspected.
The remaining raw durations have been loaded by the 0382 script but
not compared for this question. Dates, recipients and social groups
can recur. This is an internal follow-up, not external replication.

## Primary comparison

From the supplied age in days and recording date, recover approximate
recipient birth date. Require a single value per animal and a birth
date difference of at least six years (2,190 days) between recipients
as a clear separation in age, following the social categories in the
study key. Compare only the same caller and coarse behavior. Use
median call length per date, caller, context and recipient. Compare
each pair's two sets of daily medians across all date combinations.
Count a win if the younger gets the longer one and a tie as half.
Average over dates within the pair, then recipient pairs within a
caller and context, contexts within a caller, and finally callers.
Also show the mean log ratio under these weights.

Require at least 60%, the lower of both 95% intervals above half and
a one-sided permutation p at most .05. Resample callers and separately
caller groups with replacement 20,000 times. Shuffle the duration
histories of recipients within caller and context 19,999 times,
including the histories whose ages are close. Preserve the test
recipient pair weights. This diagnostic assumes exchangeability of
histories. It does not make age assignments random.

## Checks

Show scores for each context, same-sex recipients, daily medians
recorded on a common date, contrasts in which both recipients were
adults, and the subset excluding all discovery dates and recipients.
Also show all nonzero birth gaps. Use no exclusions based on sound
quality or the scores. This test cannot distinguish age, rank, family
relationship, individual variation or what any listener understands.
