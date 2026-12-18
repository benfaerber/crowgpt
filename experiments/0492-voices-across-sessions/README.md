# 0492 · Voices across sessions

**About one in ten trios was still perfectly sorted with
two sessions mixed together.** That improves to around
one in five given the session information and the right
number of calls per bird in each. The hard part is often
deciding which calls belong together within a session.

[Plan](PLAN.md) · [Results](results.json) ·
[Within date](../0491-fifteen-voices/)

## All 15 labels right up to a common renaming

For each of three birds take three calls from the first
session and two from the second. For five birds take two
then one. Choose identities uniformly without replacement
among those eligible in both sessions, then calls uniformly
without replacement per bird and session. Shuffle the 15
and give the 0491 solver their distances and the true
number of birds. Use 1,000 draws per count per eligible
session pair, weighting pairs equally within site and
sites equally.

T5 and T6 are two recording groups of harmonic contact calls
from the same six eligible male jackdaws. No date separation
is established. For wild rook nest calls A had three eligible
date pairs with three, five and three nests respectively.
B had one with seven eligible nests for three and eight for
five. Dates and birds can recur. Different eligibility makes
comparisons to 0491 descriptive.

| Exact | 3 jackdaws | 3 nests | 5 jackdaws | 5 nests |
|---|---:|---:|---:|---:|
| **Sessions hidden** | **9.70%** | **11.37%** | **0.60%** | **3.20%** |
| Largest gap tenth | 21.00% | 27.83% | 4.00% | 8.50% |
| First 75 ms | 11.60% | 3.03% | 0.90% | 0.75% |
| Duration | 4.70% | 0.42% | 0.30% | 0 |
| Level | 0 | 1.78% | 0 | 0.10% |
| **Session sizes given** | **20.70%** | **19.13%** | **3.30%** | **8.70%** |
| Largest gap tenth | 51.00% | 44.17% | 10.00% | 20.50% |
| Given the true groups on each date | 65.90% | 60.78% | 17.90% | 36.45% |

All four primary cells exceeded duration and level, and
only the five-jackdaw test missed the planned minimum
of 5% for three and 1% for five. With sessions hidden
the adjusted Rand indices were .352, .356, .277 and
.387 respectively. The fraction of actual same-bird
cross-session links found was .469, .472, .326 and .436.

## Three different amounts of information

* **Sessions hidden.** Of all draws, 10.4%, 13.2%, 2.1%
  and 6.2% respectively produced the correct groupings
  on each date considered separately. Connecting these
  by a random permutation would give 1.73%, 2.20%,
  0.018% and 0.052% exact overall.
* **Session sizes given.** Restrict the search so that
  every inferred voice has the required number of calls
  in each session. That leaves 25,200 or 113,400 possible
  partitions. Both days were sorted correctly in 25.4%,
  24.6%, 18.4% and 22.9% respectively.
* **True groups on each date.** Use the true groups and
  minimize total cross-session dissimilarity among the
  six or 120 possible correspondences. Split exact ties.
  Within-day distances are constant here. This isolates
  the matching part of the calculation.

## Large differences between dates

The three date pairs for trios at A gave 0.2%, 28.7% and
0% perfect with dates hidden. Even given the true groups
on both days, this last pair reached only 1.9%. The five
nests at A present in the middle comparison gave many of
the successes. There, **all five** matched with all 15
assigned correctly on 51/1,000 draws with dates hidden,
110/1,000 with date sizes and 439/1,000 with groups given.
In each condition only the correct one among all 120 fixed
mappings gave as many exact solutions. This assignment
test is possible here because the full roster is used
each time. The two three-nest pairs had no unique wins
among their six mappings. There is no assumption that
the 1,000 resamplings are independent biological trials.
Position, recording conditions and call context remain
possible cues.

Run `python run.py` with 0491's inputs.

**What changed.** Separate the problem of grouping calls
within a session from the problem of recognizing a returning
voice. A poor first step can obscure real repeatability,
and sometimes even the second step fails.
