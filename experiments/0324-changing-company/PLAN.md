# 0324 · Does the same crow call differently when its company changes?

Written before any call measurement was compared between companies. Only
sequence counts, dates, group labels and file names were read beforehand
(`run.py --design`), plus a synthetic check on noise (`run.py --selftest`).

## Data

The hand-marked table from 0256: 13,308 calls in 4,908 sequences from 33
identified captive crows in two populations. No audio is used. Keep the 4,654
sequences that pass 0256's checks.

**The date column is not safe, and the company label follows it.** Some files
carry a date in their name that disagrees with the typed date, often by a year.
Example: two files named for January 2014 are typed January 2013 and labelled
as the group of four, and two files named for January 2013 are typed November
2013 and labelled with the later groups. Drop every sequence whose file-name
date differs from the typed date by more than three days. That leaves 4,419
sequences from 33 birds, 179 dates and 385 files.

## What can be compared

Company changed in three cages, on four occasions.

| Regrouping | Moved birds (dates before, after) | Cages that kept their company over the same weeks |
|---|---|---|
| HL, four to three, about 1 May 2013 | greeno 12/21, greenz 12/11, white 18/16 | VL, VR |
| HL, three to pairs, winter 2013–14 | greenz 11/7, white 16/4 | HR (four), VL |
| HR, pair to four, about 20 June 2013 | ibiza 32/23, martinez 21/23 | VL, VR |
| KG, four to three, 2010 to 2011–12 | gabi 12/15 | BP, FT, RO |

Left out, with the reason:

* klaus (three to pair). His label changes in January 2012, but the files are
  still named for three birds and gabi's label still says three on the same
  dates. The label contradicts the rest of the table.
* greeno as a pair: one usable date.
* gabi alone: four dates inside one week. Reported, not tested.

A bird needs three dates on each side. The two birds added to HR were both
hatched in 2013, so that regrouping is also the arrival of young. Every
regrouping happens once, so company is tied to calendar time in all of them.

## Primary test

**Measure.** Calls per sequence: the natural log of the count, averaged within
a bird and day, then over days, then over birds in a cage.

**Statistic.** For each regrouping, take the moved cage's change (after minus
before) less the mean change of the cages that stayed the same over the same
weeks. Average the absolute values over the four regroupings. Absolute, because
the question is whether company matters, not which way.

**Null.** Within each regrouping, any of the listed cages might have been the
one that moved. Recompute the statistic for all 3 × 3 × 3 × 4 = 108
assignments. The smallest possible p is 1/108 = .009.

**Pass bar, all three:**
1. p < .05.
2. The mean absolute change is at least 10% (0.095 in log units).
3. Leaving out any one regrouping, the moved cages still changed more than the
   cages that stayed.

**What this can support at best.** Three cages. The same two or three stable
cages serve as the comparison more than once, and HL is moved twice. The exact
p treats which cage moved as arbitrary. It does not treat calls, days or birds
as independent evidence. A pass would justify asking the question again
elsewhere. It would not establish that company changes calling.

Before reading the result, the run estimates from the stable cages alone how
large a change the test would detect four times in five. If that change is
above 20%, a miss is reported as **underpowered**, not as no effect.

## Secondary

* The same test on call duration and on time between call starts (mean log).
  Holm over the two. RO has too few multi-call dates and drops out of spacing.
* Direction. Sign each relative change toward the larger company and flip signs
  exactly over the four regroupings (smallest two-sided p .125). Give t
  intervals over four regroupings and over three cages.
* Bird averages against dominance, sociability, sex and age: three measures by
  four traits, ranks within population, 100,000 permutations within population,
  Holm over 12. Birds need three dates. The three birds with dominance and
  sociability both exactly zero are treated as unscored. Repeat within cage.

## Controls

* **Drift.** Split every bird's dates inside one unchanged company into early
  and late halves. Compare the size of that shift with the shift across a
  regrouping.
* **Season.** January to April 2013 against January to April 2014 for HL and
  HR, beside VL in the same months.
* **Dates.** Repeat with dates and companies taken from file names, and with the
  typed dates as they stand.
* **Recording context.** File names show that some sessions were tests (a
  plastic crow, a predator, unfamiliar people) and these are unevenly spread
  over companies. Repeat on files with plain names only.
* **Selection by overlap.** More birds in a cage can hide part of a long
  sequence and get it dropped. Report the share flagged by company and repeat
  with flagged sequences kept at their declared length.
* **The one-second rule.** Sequences end at a one-second pause, so slower
  calling alone can cut the count. Repeat after joining a bird's sequences
  separated by less than two seconds.

There is no audio here, so there is no background-sound control and no way to
check who was really in the cage.

## No held-out half

Three cages cannot be split. Nothing is tuned: every window, threshold and
exclusion above was fixed from counts of dates. The two populations are shown
separately for the trait table.

## What each outcome would mean

* **Pass.** Company joins crowd size and caller identity as something to hold
  fixed when comparing calls. Next step is a design with repeated swaps.
* **Miss, with a detectable change of 20% or less.** Company has no large
  effect on sequence length here.
* **Miss, with a larger detectable change.** The table cannot answer this, and
  the README will say so.
* **Within-company drift as large as the shift across regroupings.** Before and
  after comparisons in this table should not be read as social effects, whatever
  the p-value.
