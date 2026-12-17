# 0325 · Do adult American Crow calls change with the season and the time of day?

**Not shown. The planned test failed, and so did its positive control.** In
unseen Macaulay recordists, adult calls were 0.14 units longer in the breeding
season than in the same person's winter recordings (95% interval −0.04 to 0.32,
p = 0.11, 106 people). The bar was 0.20 with an interval clear of zero. No
measure changed reliably at dawn.

The test was also too small to say "no". It would have found a true change of
0.25 units (about 18 ms on a 190 ms caw) four times in five, and smaller ones
less often.

**One lead is left, and it is about winter, not breeding.** Calls were shorter in
winter than in the breeding season (0.18 units, or 13 ms; 0.08 to 0.29, 301
people, each counted once). They were shorter than autumn calls by about as much
(0.16), and breeding and autumn calls did not differ (−0.02, −0.14 to 0.10).
This was looked at after the results were known, and autumn may hold young birds
that the begging score missed.

*[An audit](AUDIT.md) changed this headline.* The main number reproduced. The
first version called the lead "longer when breeding" and said it appeared in
three groups of people. Autumn calls are just as long, and about 100 people in
the second archive are also in the Macaulay set under another name. Where the
text below disagrees with the audit, go by the audit.

2026-12-16 · CPU · [Plan](PLAN.md) · [Amendment](AMENDMENT.md) ·
[Results](results.json) · [Why the control failed](diagnosis.json) ·
[Follow-up](followup.json) · [Audit](AUDIT.md)

## The season test

Breeding runs from 15 February to 20 May and stops before the first
fledglings. Winter is 1 November to 14 February. Dates are shifted 3 days per
degree of latitude. Each person is compared with themselves. One unit is the
spread between winter recording days. For duration that is half an octave, so
0.1 units is about 7 ms.

| Breeding minus winter | Development (116 people) | Held-out (106) | Second archive (107) |
|---|---:|---:|---:|
| **Duration (the one chosen)** | +0.14 (−0.03, 0.32) | **+0.14 (−0.04, 0.32)** | **+0.27 (0.09, 0.45)** |
| Harshness | +0.15 (0.01, 0.30) | +0.16 (0.03, 0.29) | +0.08 (−0.10, 0.25) |
| Pitch | −0.01 (−0.22, 0.19) | −0.09 (−0.30, 0.12) | −0.07 (−0.26, 0.12) |
| Spacing between calls | +0.01 (−0.20, 0.21) | −0.10 (−0.40, 0.18) | +0.04 (−0.37, 0.45) |
| Calls per bout | −0.02 (−0.22, 0.17) | −0.03 (−0.28, 0.19) | −0.16 (−0.49, 0.19) |

Duration was picked on development people by the rule in the plan. With Holm
over the five measures, nothing in held-out survives. The held-out test had a
standard error of 0.09, so it would usually have missed an effect this small.
It does not show that calls are the same in both seasons.

## Time of day

On development people, pitch looked higher within an hour of sunrise than in
the middle of the day (+0.26, p = 0.006). It was **−0.02** in held-out people
(p = 0.84) and +0.12 in the second archive (p = 0.41). That lead is gone.
Macaulay times are when the outing began, not when the call was recorded, which
would weaken a real effect.

## The positive control

The plan said the begging score had to rise in summer at least twice as much in
crow windows as in crow-free windows of the same recordings.

| Dependent young minus winter, same person | Crow windows | Crow-free windows | Planned rule |
|---|---:|---:|---|
| Development | +21 points | +19 | fails |
| Held-out | +19 points | +13 | fails |
| Second archive | +20 points | +7 | passes |

The score does find begging. It separated birds an observer marked young from
birds marked adult with an AUC of 0.94, firing on 85% of the young and 16% of
the adults. Observers may have judged age partly by ear. But it also fires on
summer audio where BirdNET hears no crow. Most of that is in recordings that
hold begging elsewhere, so it may be faint begging. Where no crow window fired,
the background still went from 7% to 12% in development, and by 9 points within
person in held-out.

The plan said to read nothing else if this failed. I went on, with new rules
committed before held-out was opened, because the season test keeps young birds
out by date and does not depend on the score. **Everything above is therefore
exploratory.** Of the two replacement controls, the begging one passed in both
sets. The other asked the call meter to find longer calls in summer with no
screen. It did in the second archive (+0.37, Holm p = 0.006) and just missed in
held-out (+0.24, Holm p = 0.08).

## Is the longer call real?

Checked after the results were known, so none of this confirms anything.

| Duration, breeding minus winter | Held-out and second archive together |
|---|---:|
| As planned | +0.20 (0.08, 0.33), p = 0.003 |
| Pre-laying only, when the begging score has not risen | +0.20 (0.05, 0.36) |
| Egg and nestling weeks only | +0.16 (0.00, 0.33), p = 0.08 |
| Stricter begging screen (below −4) | +0.23 (0.10, 0.37) |
| Loud calls only | +0.26 (0.09, 0.44) |

* **Leaked begging** does not explain it. It is there before any eggs.
* **Background noise** does not explain it. The same winter bouts laid over
  spring background measured 0.02 units *shorter* (−0.09 to 0.06). Bouts lost
  in spring noise were not the short ones.
* **Not settled:** comparing each winter only with the spring straight after it
  gave +0.16, −0.02 and +0.18, with every interval including zero. A person may
  change equipment or place between years, and northern crows winter further
  south, so the winter birds may be different birds.

Harshness leaned the same way in all three sets. It is a weaker lead because
background alone moves it.

## Also measured

* **The background knows the season as well as the crows do.** A classifier
  trained to tell breeding from winter ranked a person's recordings correctly
  71% of the time from crow windows and 67% from crow-free ones in held-out
  people. In the second archive it was 61% and 71%.
* **Rattles** showed no consistent seasonal pattern across the three sets.
* **Company** did not differ between breeding and winter in any set.
* **Evening against day** and the **yearly curves** did not carry over from
  development to the other sets after correction.

## Data and limits

20,097 recordings with a date and place, after removing exact duplicates and
282 that had trained the begging score. 8,200 of them, from 3,156 people, had at
least two measurable adult calls: 81,333 calls in all. Only people who recorded
in both seasons carry the season test.

* "Adult" means "not flagged as begging". The score missed about 15% of birds
  marked young, and a first-winter bird counts as an adult here.
* Nobody identified individual crows. Different birds, not changed birds, could
  produce a difference.
* The calendar rule is a rough shift with latitude, not nesting records.
  Duration stayed positive at 0 and 4.5 days per degree, but fell to +0.06 in
  held-out at 4.5.
* The call finder was checked on synthetic calls (`check_meter.py`), where duration was within
  5 ms and pitch within 5 Hz, and on twelve spectrograms. No hand counts exist.

## Departures from the plan

1. Continued after the failed positive control, under the amendment.
2. The begging screen was checked against observers' age marks in all three
   sets during development. No call measurement was compared there.
3. The yearly curves used at most four days per person and stage, a limit the
   plan did not mention.
4. The background check planned 300 bouts. 195 could be measured in both
   backgrounds. Nothing stopped a background coming from the bout's recordist.
5. The table of duration checks was added after the results.

## To run again

In the representation BirdNET environment: `catalog.py`, `windows.py`,
`measure.py`, `run.py develop`, `diagnose.py`, `run.py confirm`, `followup.py`.
For the audit: `audit_audio.py`, then `audit.py`.

## What changed

Do not give the model a date on the strength of this: no seasonal change in how
adults call was established. Do balance date in any embedding test, because the
background alone gives the season away. Treat the begging score as partly a
summer score, and always report it on crow-free audio beside its crow windows.
"Caws are shorter in winter than in the rest of the year" is worth one clean test
on birds recorded by a fixed microphone all year, with autumn included, or on
about 170 or more new people. That is what it takes to reach p < 0.05 for 0.20
units four times in five. Match people across archives by their recordings, not
by name: the two sets used here overlap.
