# 0420 · Pair timing did not reliably identify a marmoset in a trio

**No clear transfer.** The true listener beat 64.94% of
alternatives, just under the specified 65%. Among the animals
represented in both parts of the test it beat only **55.45%**.
It was never the first choice for any of 11 queries.

[Plan](PLAN.md) · [Measurements](results.json) · [Finch rule](../0415-which-bird-is-listening/)

## Different clock and new social setting

Enroll with all 107 two-animal recordings from 2022. In 25 later
trios in 2023, try to identify each animal from the time it
takes to begin after another caller finishes. Use consecutive
calls with a change of caller, no prior overlap, no tied start
and a gap of 0–7 s. Take 14 equal bins and the same smoothing and
distance as 0415. Pool all eligible delays per individual within
each context. Require 20 to enroll and ten for a query.

| Setting | Enrolled | Query animals | Rivals beaten | Name-shuffle p |
|---|---:|---:|---:|---:|
| Planned | 29 | 11 | 64.94% | .04676 |
| One or more replies in each | 37 | 15 | 60.56% | .03015 |
| Each trio separately | 29 | 11 | 61.37% | .08676 |
| Only replies to new callers | 29 | 10 | 62.14% | .14535 |
| Exclude the corrected file | 29 | 10 | 62.50% | .11299 |

The shuffle keeps repeated appearances together and permutes
only represented names, as in 0415. The main null mean is **55.22%**.
The true listener's median rank among 29 was fifth, with a mean
of 10.82 and a range of 3–26. Among same-sex alternatives the
score drops to 58.14%. Merely matching average call numbers per
session gives 60.55% overall and 64.55% among represented names.
Median delay gives 56.01% overall. Trimming each recording to 30
minutes leaves the planned ranks unchanged. These animals' stable
call rates and changes of activity in trios are known from prior
work. The tests give no clear evidence for the added value of a
reply profile.

## A single reply when there are two candidates

Hold the previous caller fixed and predict which of the other
two comes next from the observed gap, using the two old profiles.
Give each responder equal weight within a session and preceding
caller. Both must have profiles and both must have responded
at least once. On 468 events in 19 comparisons from 14 recordings
the accuracy was **49.3%**. A threshold halfway between their
reference medians gave 51.9%.

## Data checks

* Use the same version choices as the supplied analysis. Divide
  frame indices by 41.33024155 Hz at stored precision. Every one
  of the 11,450 pair calls matches an independent feature table on
  session, caller, partner, start frame and duration. The source
  caller is in the second identity column. One session has no calls.
* Among the 3,830 trio calls, one has start and end reversed. The
  earlier annotation has the exact two frame indices in the other
  order. Use that ordering. No general swapping of endpoints.
* The accompanying study describes 42 pair participants and 19
  also in trios. Lowercasing the actual recording names recovers
  40 in the pair files and 17 in both contexts, including silent
  tracks. Two roster entries have no corresponding pair file.
  Preserve the missing records in the coverage assessment.
* Sessions are shared by both reference animals and by three
  query animals. An earlier caller can shift a responder's timing
  and a third animal can get in first. Sessions are not independent
  samples of listeners.

Run `run.py` in the 0415 environment with the [local data](../../data/research/outside-primate-timing/ORIGIN.md).
Tests cover the response clock, ties, overlaps, timestamp repair,
caller orientation and clipping.

**What changed.** Keep the listener result specific to the finch
recordings. In a new cohort compare against calling rate and
against only the animals actually tested in both settings.
