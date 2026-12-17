# Audit of 0324

**The headline stands: this table cannot say whether company changes calling.**
Every primary number was reproduced from the raw rows with separate code. Two
supporting points were weaker than written, and the README now says so. The
5.7% depends on the minimum number of dates, and the season comparison does not
argue against an effect.

Run `audit.py` (about 20 seconds, CPU). Numbers are in [audit.json](audit.json).
It shares no code with the analysis. The calendar windows and the rule for
reading a date from a file name are the author's, because they are part of the
definition and were committed with the plan.

## 1. Plan before result

`PLAN.md` and the code went in at 20:08:01 (3278d0a) with no results file.
Results went in at 20:11:16 (de8b25d). The only code changes between them were
the log-of-zero guard, the null handling and the added exploratory block. The
windows, the three-date minimum and the statistic did not change. The README
matches the plan, with one small omission: the plan promised to report gabi's
dates alone, and they are only in `results.json`.

## 2. Primary number

| | Published | Recomputed |
|---|---:|---:|
| Clean sequences with an agreeing date | 4,419 | 4,419 |
| Mean change, either direction | 5.7% | 5.7% (0.0555 log) |
| p over 108 choices of cage | .74 | .741 |
| Toward larger company | −5.4%, interval −25% to +19% | the same |
| Call duration | 3.3%, p .94 | 3.3%, p .935 |

All thirteen cage changes in the main table match to the decimal.

One phrase was wrong. The 10.3% is not how far the unchanged cages moved "among
themselves", because their baseline included the cage that moved. Compared only
with each other they moved 12.9%. This helps the conclusion.

## 3. Ways it could be wrong

**The three-date minimum. This matters.** Three was fixed in the plan, but it
gives the smallest effect of any minimum from one to seven.

| Dates needed each side | Mean change, either direction | p | Toward larger company | p |
|---:|---:|---:|---:|---:|
| 1 | 11.0% | .81 | −9.9% | .28 |
| 2 | 11.2% | .63 | −10.1% | .19 |
| **3 (planned)** | **5.7%** | **.74** | **−5.4%** | **.37** |
| 4 | 16.9% | .79 | −14.4% | .12 |
| 5 | 25.6% | .48 | −20.4% | .06 |
| 6 | 25.6% | .48 | −20.4% | .06 |
| 7 | 22.6% | .44 | −18.4% | .07 |

No choice passes, and the direction is always the same: shorter sequences in
larger company. I slid each cage's daily values along its own dates, which
keeps noise and drift and removes company. The best of the seven minimums looks
this good in 11% of those worlds. So it is not a finding, but 5.7% should not
be read as "the change was small".

**The season comparison does not argue against an effect.** The README set +8.5%
(four to a pair) against +8.7% (a pair to four). Each is an average of two
birds, and the birds disagree: greenz +58% and white −25%, ibiza −0.5% and
martinez +19%. Resampling days gives −22% to +51% and −9% to +30%. The two
averages agree by luck.

**Recording protocol changed with company.** Test sessions (a plastic crow, a
person, other trials) were 4 of 23 files before HL went from four to three and
16 of 27 after. They were 6 of 35 before HR grew and 20 of 39 after. Inside one
bird and one company, test sessions moved sequence length by −0.49 to +0.52 log
units, with no common direction. On plain sessions only the change is 12.6%
either way, p .81.

**Hidden calls.** None of 10,003 calls in recordings with several marked birds
overlaps another bird's mark. Chance would put 0.4% to 3.5% of the tested birds'
calls there, so overlapped calls were left out of the table. I deleted calls at
the chance rate from recordings where the answer was known. That shortens
sequences by 2% to 4% on every side of every regrouping, and the two sides of
any regrouping differ by about 2% at most. It is real, and too small to matter
here.

**An unchanged cage that changed.** VR probably lost a bird by early 2014:
greeno is then labelled as paired with whitestripes and recorded in VR files,
while her own label still says VR, seven birds. She has too few 2014 dates to
count, so cutting VR at the end of 2013 changes nothing (p .74). Removing VR
gives p .83. Removing VL gives p .75.

**Duplicates.** No repeated sequence touches the test. The one repeated shape in
the clean set is two separate sequences minutes apart on a coarse time grid.

**Drift or just noise?** The drift is real. For the six birds the early-to-late
shift inside one company is 0.33 log units, against 0.15 when the same dates are
shuffled (p .0002). The shift across regroupings, 0.15, is about what shuffled
dates give (0.13, p .24). "Larger than the shift across a regrouping" is less
certain in the fairer five-date version: five of six birds, sign-flip p .25.
"At least as large" is safe.

## 4. Could it have found a real effect?

I planted changes in the slid tables, which carry the real unequal noise.

| True change | Planned test, mixed directions | Planned test, one direction | Signed test, one direction |
|---:|---:|---:|---:|
| none | | .06 | .04 |
| 20% | .31 | .32 | .51 |
| 30% | .53 | .51 | .77 |
| 40% | .70 | .69 | .91 |
| 50% | .81 | .80 | .97 |
| 75% | .98 | .95 | 1.00 |

The published "between 50% and 75%" holds for the planned test. The table is not
blind, though. A change in one direction of about 40% or more should have shown
in the signed test. Below that, nothing can be said. **Underpowered** is the
right word.

The estimate of "about 10 regroupings for a 20% change" rests on five degrees of
freedom of drift. The plausible range is **6 to 50**.

## 5. Raw examples

There is no audio with this table, so no spectrogram could be made and nobody
can confirm from here that a mark is a crow call or belongs to the named bird.
I drew the marks for the busiest recording on each side of each regrouping
(`data/experiments/0324-changing-company/marks.png`) and read them. Stated
counts match the marks drawn, calls inside a sequence are less than a second
apart, and the flagged sequences are the ones the rules should drop. Some
recordings include birds from other cages (22 of 417 files, and in one KG file
birds from four cages), so the label says who shared a cage, not who could be
heard.

## Verdict

**Stands.** It is an underpowered miss, not evidence of no effect. The README's
opening and three supporting passages were corrected. Of the twelve trait
correlations I recomputed the largest, call duration with dominance (rho .34,
p .074), and calls per sequence with dominance (rho .28, p .15). Both match.
