# 0477 · Can we read the calendar after erasing the dates?

[0471](../0471-yesterdays-rule) and
[0476](../0476-history-or-confusion) used switches or known previous
dates. Try the reverse. We have seen the schedules, example days,
the published aggregate result and earlier analyses on these birds.
There is one final session per target. Eleven listeners have eleven
targets, one has ten. Every relevant target × foil cell has data.
This is a new retrospective test with the decoder frozen here,
not an untouched prospectively collected sample.

**Input for one listener** is a square array of final-day wait
fractions, rows for the rewarded category in arbitrary order, columns
for presented types in that same order. Drop the diagonal. No
dates, trial numbers, timestamps, counts, earlier days, filenames,
rewarded choices, audio, names, categories or choices by other
birds. Missing a target? Discard that column as well. Do not tune
any weights on the scores.

* Center each row by its average over other types. Score a possible
  calendar by the excess wait rate for the immediately preceding
  target, plus half for the one two tasks ago, a quarter for the
  one three ago, and so on, summed over all tasks. No wrap. Give
  every task equal weight. This is a fixed preference for recent
  predecessors. Enumerate **every** order separately for each bird.
* Select the highest-scoring sequence. Primary result is how many
  **directed adjacent transitions** it reconstructs, versus the
  expectation under random ordering. Give the identity of positions
  in terms of the true chronological index, not dates or source
  labels. Also show pairwise chronological order accuracy (50%
  chance), full-sequence hits, each true order's rank in the
  scoring function, and average positional error. Report exact
  combinatorial reference probabilities for adjacent hits and rank
  under an arbitrary sequence, conditional on each fixed prediction.
  The schedules may have been designed with additional constraints,
  and the score was motivated by results in this dataset.
* Diagnostic comparisons using the same decoder. Symmetrize the
  fractions to remove directional information. Subtract expected
  difficulty per target and foil from other playback boxes (no
  calendar information). Test a simple immediate-predecessor-only
  score. Report each separately, with all listeners. The disclosed
  failures matter as much as the best recovered calendars.
* Check the unrestricted enumeration against brute force on small
  cases, test permutation equivariance and verify that changes to
  dates or counts cannot reach the primary decoder. Save a reusable
  date-free procedure.
