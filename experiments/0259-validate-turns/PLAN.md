# Does a pair have a repeatable fast direction on different days?

After 0258, before examining cross-caller timings in the larger
population. The smaller group had one striking pair and many sparse
files. Test the larger group alone. The predicted quantity is the
direction of a difference between the same two individuals, not
which of them will answer a particular call.

## Primary

Use the same-group 0258 definition, with flagged annotations kept
as barriers. Require a common date, group and group size in a file.
Order the complete table by start. Only score adjacent unflagged
sequences of two different birds, with no overlap in either or with
neighbors. Both directions must occur in that file for that pair
with gaps in [0, 60] seconds. Write the score of a switch as
exp(−gap in seconds), which weights gaps under a second most.
Choose direction by sorted individual codes, held fixed across dates.
Compute the difference in mean score for the two directions, then
average over files for that pair on the same day.

Include pairs with at least three such dates. Multiply the daily
differences for each unordered pair of distinct dates of the
same pair. Average these products within pair then across pairs,
equally. A positive product means consistency. Test the statistic
one-sided by 200,000 random sign flips with seed 259, flipping all
differences on each calendar day together. Use exact enumeration
if 17 dates or fewer. Require at least three pairs, 12 dates,
positive statistic, p < .05, and a positive statistic after dropping
any one pair. These are conditional sign flips. They preserve
coverage, within-day coupling and magnitudes, and assume independent
symmetry across dates. No independence implied for individual gaps.

## Checks

Report paired coverage, sign agreements, gaps near zero, shorter
and longer gap cutoffs, whole-file exclusions and pair-only files.
Check sensitivity to a strict 300 ms boundary, a one-second boundary,
call length, number of calls, the two birds' activity in the file
and leaving out one individual. Inspect whether a faster direction
persists after subtracting a simple exposure prediction. A natural
reference is the direction in which the more active bird starts.
Use these to diagnose the primary only. Other measures or tests
are exploratory. Profile the closer calls before planning any
further studies.

The gaps can contain missed or ignored sounds. No result can turn
the opportunistic marks into observations of all calls or identify
an intentional reply, causal influence or meaning.
