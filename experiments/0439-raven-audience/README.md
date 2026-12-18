# 0439 · Who was nearby when a raven called under attack?

**Faster calls picked the audience with the victim's kin present
and the aggressor's partner absent in all eight comparisons of
the same opponents.** There are only six eligible pairs. The
study already found effects of kin and partners. This is a test
of how much one could recover about the audience from the
*observed* rates in these events, knowing those findings.

[Plan](PLAN.md) · [Results](results.json) · [Code](audience.py)

## How we counted

The 103 recorded attacks were forced retreats with a defensive
call and both birds identified. The rate divides the number of
calls by the duration of the encounter. There is no separate
count, duration or audio in this table. Observers recorded
bystanders within about 25 m and proximity within about 1 m.
Partner includes loose and strong bonds as well as pair bonds.

The first bird in each dyad is the aggressor. There are 28
aggressors, 29 victims, 40 distinct individuals and 81 ordered
dyads. Age, sex and bonding categories agree within bird across
roles. Every row is distinct and positive. There are 94 unique
rates, 91 at two decimal places. The original study excluded
birds without known bonds and tested close proximity separately.
All 103 rows here have bond categories for both participants.
Its post hoc tests used model estimates with adjusted sample
sizes. The descriptive counts here use the raw observations.

| Victim kin | Aggressor partner | Attacks | Median rate | Mean rate |
|---|---|---:|---:|---:|
| Yes | No | 44 | 8.48 | 9.41 |
| No | Yes | 46 | 3.37 | 3.40 |
| Yes | Yes | 9 | 5.15 | 5.37 |
| No | No | 4 | 5.11 | 5.44 |

## Which of the first two audiences was present?

Select one attack of each kind. Choose the first audience for
the higher rate, with half credit for ties. First average over
comparisons for the same pair, then pairs per victim, then victims.
Only six pairs were recorded in both circumstances (14 attacks).
Each had its own victim and its own aggressor. **All six**
showed the predicted direction. One of 64 sets of victim-level
signs matched this, meeting the specified criterion. Reversing by
aggressor gives the same result.

* **Dependence matters.** Two birds who were victims in one
  eligible pair were aggressors in another. After seeing the
  result we grouped the comparisons into four sets connected by
  either role. One of 16 sets of signs matched the result (.0625).
  Even these sets could have shared bystanders or feeding days.
  No sign calculation here uses random assignment of audiences.
* Gaps between the slower of the fast calls and the faster of
  the slow calls by pair were 0.11, 2.34, 5.71, 6.02, 7.50 and
  12.34. The smallest ratio was 1.025. Whole-number rates tie
  once, tenths preserve all eight wins.
* Restricting flock size to within two birds leaves five wins
  of five comparisons across five victims. Rank difference
  ties on every comparison of the same opponents. Larger flock
  size scores 50% on the original six pairs.
* One record reports an aggressor's partner in close proximity
  while coding that bird as absent from the audience. Dropping
  it changes no primary comparison. Dropping all 24 events with
  **any** of the four proximity indicators leaves five wins of
  five comparisons in just four pairs.
* Allowing a different opponent but keeping the caller gives
  94 of 98 wins, **95.3%** with 17 callers weighted equally
  (16 above half). Matching the aggressor instead gives 93 of
  98, 94.5% over ten aggressors. All 2,024 unrestricted pairings
  give 95.6% for rate, 65.4% for rank difference and 53.6%
  for flock size. These are reused comparisons of 90 attacks.

## A single event with both participants held out

Remove **all** records of either bird in either role. Use only
the first two audiences for training. Cut at the midpoint
between adjacent training rates maximizing balanced accuracy
(including constant rules, taking the upper middle best split).
At least 27 and 33 training examples remain, respectively.
Thresholds range from 4.06 to 5.68. A score above threshold
predicts the first audience.

**40 of 44** and **37 of 46** were correct, giving **85.7%
balanced accuracy**. All were scored. The first audience was
predicted for seven of nine events with both cues and three of
four with neither. This binary rule cannot assign all four
audiences. The repeated training sets, event selection and
shared context limit generalization. No new population was tested.

## What changes when only one label changes?

Use the same caller at least, allow the opponent to change, and
weight callers equally. Predict higher with kin, lower with the
aggressor's partner. Entries in the last column also require
the same opponent.

| Contrast | Attacks | Callers | Correct | Same opponents |
|---|---:|---:|---:|---:|
| Kin present vs absent, partner absent | 44 / 4 | 3 | 100% | None |
| Kin present vs absent, partner present | 9 / 46 | 6 | 97.2% | 66.7% over 3 callers |
| Partner absent vs present, kin absent | 4 / 46 | 3 | 90.5% | None |
| Partner absent vs present, kin present | 44 / 9 | 6 | 82.8% | 66.7% over 3 callers |

The two indicators are opposed in 90 of 103 attacks. There is
little support for untangling them within the same opponents.
Faster rates could reflect shorter attacks as well as more
calling. We cannot tell whether bystanders responded, which
bird was being addressed, or what the caller intended.

Run `python run.py` with NumPy and the original workbook available.

## What changed

A single measured call rate predicts a particular contrast of
social circumstances remarkably well in these records. A follow-up
needs attack duration, pulse counts, uncensored silent retreats,
dates, and situations where only one audience label changes.
