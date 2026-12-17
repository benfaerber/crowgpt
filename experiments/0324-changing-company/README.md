# 0324 · Does the same crow call differently when its company changes?

**This table cannot tell us.** Six captive crows were usably recorded before and
after a change of company, in four regroupings across three cages. Their calls
per sequence shifted by 5.7% on average beyond the cages that stayed the same.
The unchanged cages, scored the same way, shifted by 10.3% over the same weeks
(p = .74). The test could only have caught a change somewhere between 50% and
75%, so this is an **underpowered** miss. It is not evidence that company makes
no difference, or that the change was small: the 5.7% rises to as much as 26%
if each bird needs more than three dates a side, still without passing.

*An [audit](AUDIT.md) reproduced the numbers and upheld the conclusion. It
reworded the last two sentences above and changed the passages marked "audit"
below.*

[Plan](PLAN.md) · [Results](results.json) · [Source table](../0256-independent-sequences/README.md)
· Run `run.py` (25 seconds, CPU)

## The planned test

Calls per sequence, averaged by day, then by bird, then by cage. "Relative" is
the moved cage's change less the mean change of the cages that kept their
company over the same weeks.

| Regrouping | Birds | Moved cage | Unchanged cages | Relative |
|---|---|---:|---|---:|
| HL, four to three, May 2013 | greeno, greenz, white | +9.3% | +5.0%, +7.8% | +2.8% |
| HL, three to pairs, winter 2013–14 | greenz, white | +11.3% | +12.7%, −8.0% | +9.3% |
| HR, pair to four, June 2013 | ibiza, martinez | −3.9% | −0.9%, +1.3% | −4.1% |
| KG, four to three, 2010 to 2011–12 | gabi | +5.0% | +3.1%, −22.0%, +18.5% | +6.6% |

The bar was p < .05, a mean change of at least 10%, and moved cages ahead of
unchanged ones with any regrouping left out. All three failed.

| Measure | Mean relative change, either direction | p | Smallest change tried that it caught 4 times in 5 |
|---|---:|---:|---:|
| **Calls per sequence (primary)** | 5.7% | .74 | 75% |
| Call duration | 3.3% | .94 (Holm 1.0) | 30% |
| Time between call starts | 11.2% | .90 (Holm 1.0) | 100% |

p compares the cages that moved with all 108 ways of choosing one cage per
comparison (81 for spacing, where one cage had too few multi-call days).

## The pattern that looks like a result and is not

In all four regroupings the birds gave slightly shorter sequences in the larger
company, 5.4% on average. A t interval over the four runs from −9.4% to −1.3%,
which seems to exclude zero. Two reasons not to believe it,
and a third that the audit withdrew:

* Four matching signs happen by chance one time in eight (p = .125). That is
  the smallest p four regroupings can give.
* The four values happen to lie close together, so that interval is too narrow.
  Using the drift actually seen in unchanged cages it runs from **−25% to
  +19%** (added after seeing the result).
* *Withdrawn by the audit.* This README first argued that the direction falls
  apart with season held fixed. From January–April 2013 to January–April 2014
  the HL birds (four to a pair) rose 8.5% and the HR birds (a pair to four) rose
  8.7%, while the VL pair fell 4.0%. Those are averages of two birds that
  disagree (greenz +58%, white −25%; ibiza −0.5%, martinez +19%), with ranges of
  −22% to +51% and −9% to +30%. They say nothing either way.

The audit found the same direction at every minimum number of dates from one to
seven, by 5% to 20%. The best of those seven looks this good in 11% of tables
with company removed, so it is still not a finding.

## Controls

* **Birds drift this much anyway.** Between the early and late dates of one
  unchanged company, the same birds shifted by a mean of 0.33 log units, about
  39%. Across a regrouping they shifted by 0.15, about 16%. Half-splits use
  fewer dates and are noisier, so I added a fairer version: five dates each
  side of the regrouping against five dates each side of every other cut. It
  points the same way, 0.19 across a regrouping and 0.27 at ordinary dates.
  Duration and spacing also moved less across regroupings than within companies.
* **The date column has errors, and the company label follows them.** In 30
  files (235 clean sequences) the date in the file name is more than three days
  from the typed date, often by a year. For seven of those files, 83 sequences,
  the file-name date puts the birds in a different company. The main test drops
  all 235.
* **No other choice passes either** (audit: the p-values agree, but the sizes
  run from 3% to 13%). p is .94 with dates taken from file
  names, .95 with typed dates, .81 on files with plain names only, .78 with
  flagged sequences kept, and .96 after joining sequences less than two seconds
  apart.
* **Hidden calls.** Flagged sequences rose from 5 of 340 to 20 of 208 for ibiza
  after two birds joined, and the later ones were longer. A bigger group can
  therefore shorten the clean sequences without any change in calling. Keeping
  flagged sequences did not change the result.

## Dominance, sociability, sex and age

Nothing survived. Across 24 to 31 birds the twelve rank correlations ran from
−.07 to +.34, and every Holm-corrected p was at least .88. The largest, longer
calls in more dominant birds (rho .34, p = .074), was .61 in one population and
−.03 in the other. With this many birds only a correlation of roughly .6 would
be likely to survive the correction. Cage-mates are not independent, which
makes even these p-values generous.

## Limits

* Three cages. HL was moved twice with the same birds, and VL is a comparison
  in three of the four rows.
* Every regrouping happened once, so company, season, age and recording habits
  change together. The two birds that joined HR were hatched that year, so that
  row is also the arrival of young.
* klaus was left out. His label changes from three birds to a pair in January
  2012 while the file names and gabi's label still say three.
* The dominance and sociability scores are one number per bird, even for birds
  that changed groups.
* There is no audio here, so no background-sound control and no check on who
  was in the cage. There is no held-out half, because three cages cannot be
  split. Nothing was tuned.

## Departures from the plan

None in the planned tests, which were run once. Added after reading the result
and marked `exploratory` in `results.json`: the matched-date drift check, the
signed interval from unchanged cages, the count of date conflicts by company,
and the number of regroupings needed. One code change after the run silenced a
log-of-zero warning and wrote missing values as null. The planned numbers were
identical before and after.

## What changed

Do not cite this table for or against an effect of company, and do not build
anything on one. Before-and-after comparisons of one crow need a drift
baseline: here a bird's sequence length moved more within an unchanged company
than across a regrouping. Anyone using the table again should take dates from
file names and distrust the group label where the two disagree. An answer needs
repeated swaps. At this amount of recording, about 10 independent regroupings
would show a consistent 20% change in calls per sequence and about 31 would
show 10%. Those counts are rough: the audit puts the first between 6 and 50.
Swapping company back and forth within a season would need fewer, because each
bird would supply its own baseline.
