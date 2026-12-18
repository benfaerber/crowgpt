# 0421 · Changing parents breaks the twin match

**4/10 correct**, across five pairs of young marmosets.
Learning an individual's reply times with one parent did not
tell the twins apart when responding to the other parent later.
With the **same** adult across periods the result was 8/10,
also too little evidence to conclude that the profiles were
reliable. The same adult can influence both the opening and
how the exchange unfolds.

[Plan](PLAN.md) · [Scores and sample sizes](results.json) · [Older marmosets](../0420-pairs-to-trios/)

## Learn early, test later

Each youngster had an individual exchange with each of two
adults. Take the gap between a parent's final pulse and a
youngster's following start within seven seconds. Pool the
youngster's replies by adult in each half of the ordered record
columns. Use the same 14-bin smoothed histograms as 0420.
Given two early profiles with one parent and two later ones with
the other, assign both names by minimizing total distance.
Repeat with the parent roles reversed. Enrollment had at least
86 replies per profile and test profiles at least 46.

| Task | Correct | Joint-swap p | One delay |
|---|---:|---:|---:|
| **New parent later** | **4/10** | .813 | 50.2% |
| Same parent later | 8/10 | .125 | 56.0% |
| New parent, all periods pooled | 4/10 | .813 | 48.5% |
| Both adults to the sibling setting | 2/5 | .813 | 48.2% |
| Adult's reply to each twin, new adult later | 8/10 | .125 | 52.5% |

For the main test, two twin pairs were assigned correctly
with either parent as reference and three pairs were assigned
incorrectly both ways. Flip the identities of the twins in
each later set, using the same flip for both directions. There
are 32 assignments conditional on five sets of twins, who share
only two parental pairs. One-delay accuracy uses the 0417
probability rule with equal weight per youngster. Average calls
per recording get 70% and median delay 60% in the main test
with half credit on ties. Ten seconds of delay or measuring
from the first pulse end both give 4/10. Keeping only code 1 at
both ends gives 5/10.

## Recover the recording boundaries

* The stored 216 cells contain 412 recordings, with one to
  three apparent 30-minute sessions per cell, separated on
  the concatenated clock by 600 s. The slot of every last start
  agrees with the count of dates in its cell. Keep slots separate
  and use column order because individual dates can be malformed.
* Of 79,064 marked starts, 45 have disordered or nonpositive
  intervals, 28 share their onset with another mark on the same
  channel and one meets both conditions. These 72 can break an
  exchange but cannot enter it. Retain starts without a known
  call category in the timing analysis.
* An additional check resolves a discrepancy with the paper's
  call totals. The first column, present for only one cohort,
  accounts for exactly 2,488 additional offspring and 510
  additional adult calls. The remaining nine columns contain
  53,363 offspring and 22,703 adult calls in 404 recordings,
  matching the reported totals. Excluding the first column gives
  the same main assignments, 4/10.

Run `run.py` in the 0420 environment with the second table
in the [local provenance](../../data/research/outside-primate-timing/ORIGIN.md).
Tests cover swapped assignments, exact probabilities, ambiguous
marks and the final-pulse rule.

**What changed.** A listener's early timing is insufficient here
once the adult changes. Future tests need to keep apart who
started the exchange and who answered.
