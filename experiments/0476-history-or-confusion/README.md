# 0476 · History or confusion?

**Both.** On the study's final days, adding the past reward schedule
to a model of current call similarity improved predictions for all
12 birds. In a pair of unrewarded trials from the same day with
one interruption, the model identified which example the bird waited
for **65.95%** of the time, up from **59.60%**. Learning history
helped more than adding today's task to a history model (+2.52
points). The new question was motivated by earlier analyses of
the same data.

[Plan](PLAN.md) · [all scores](results.json) · [implementation](learned.py).
Run `python run.py` in the environment for
[0474](../0474-two-maps-one-rule). The date reader in
[0472](../0472-what-carried-over) now retains the last assignment
date. Re-running that test gave identical results.

## Held-out decisions

Start with 59,084 accepted unrewarded trials on 131 final test
dates. A bird can interrupt a call and move on, or wait. Waiting
on an unrewarded type costs time. Compare two different types on
the same date with opposite decisions. Across 6,937,619 such
overlapping pairs the model predicts which type drew the wait.
A tie gets half. Give each included day equal weight within
listener, then average over listeners. A constant score yields
50% and one bit of loss. Lower loss is better.

| Information available | Rank | Loss, bits | First names only | Held-out box |
|---|---:|---:|---:|---:|
| Foil type | 53.68% | .997 | 53.50% | 53.64% |
| Add acoustic distance | 56.97% | .978 | 56.81% | 56.56% |
| Add family instead | 56.54% | .977 | 57.35% | 56.60% |
| Full current task | 59.60% | .968 | 58.80% | 58.25% |
| History and foil type | 63.42% | .911 | 64.20% | 63.01% |
| Current task plus yesterday | 61.03% | .939 | 60.68% | 60.08% |
| Current task plus history | 65.95% | .881 | 65.75% | 64.89% |
| Also history of other family members | 66.78% | .874 | 66.58% | 65.71% |

Every model includes foil type. The current task supplies the
rewarded category through directed target-foil indicators, the
same-family flag and the corrected classifier distance. History
supplies days since the foil was last eligible for reward anywhere
in the logs, including earlier training. Use separate indicators
for 1, 2, 3, 4–5, 6–10, 11+ relative to no recorded assignment.
Whether food was actually earned is immaterial to these features.

Fit a logistic model of score differences on the other listeners.
The loss for each direction is weighted by its observed count,
with equal listener weights, an average weight of 100 per training
day and a penalty of one times the squared coefficient norm. No
fitting to the held listener's decisions. First names means first
logged example filenames, 33,630 trials and 118 days with eligible
pairs. A held-out box excludes every bird that used it.

## How much is new?

* Adding history to the current task saves .086 bits and gains
  6.35 points. Conditional intervals from resampling the twelve
  held-out listener scores are .068–.104 bits and 5.31–7.35 points.
  All twelve gains have the same sign for both measures, including
  first-only and box-held-out checks.
* Compared with including yesterday alone, the full schedule gains
  4.92 points and .058 bits. The rank improves for all twelve.
* Adding the family of today's target to a model with sound distance,
  history and foil type saves .004 bits. Adding history of relatives
  to the full model saves .008. Neither isolates a semantic effect.
  Family can correlate with acoustics and previous training.
* These intervals describe variation across the held-out scores.
  Training sets overlap, the task order is observed and the first
  presentation of a name need not contain only unfamiliar sounds.
  Conditional pair accuracy is not single-trial accuracy.

## What changed

A useful predictor of confusion on the published final dates is
**when this bird last had a reason to wait for that type**.
The effect extends beyond the previous night. We should ask how
much of the earlier schedule can be recovered from choices alone
and measure which category effects survive controls for it.
