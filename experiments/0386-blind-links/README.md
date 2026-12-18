# 0386 · Is there independent evidence for the two names?

Adding a second listener to 0374 put a recorded partner first for
**8 of 16** partnered rooks. Using just the older listener's strongest
assignment per event already got 9. Seven first choices remain if we
keep **only mistaken assignments**, scored against the strict timing
and identity labels. A social link can look plausible even with weak
local evidence.

## Development recordings

[Plan](PLAN.md) fixed before seeing the 0385 scores. Ask the
independently trained tracks from [0385](../0385-voices-in-time/)
for evidence near each candidate onset or joint interval. Refit
the probability of a correct assignment on the other colony.
For each event give its strongest proposed assignment the weight of
its probability. No social labels enter the fit. Normalize the sum
for a link by the geometric mean of the two estimated activity counts.

| Input | First in A /12 | First in B /4 | Total /16 | Ranks mate above same-sex rival |
|---|---:|---:|---:|---:|
| Observer participants | 10 | 4 | 14 | 96.9% |
| 0356 | 5 | 0 | 5 | 72.5% |
| 0374 all | 6 | 1 | 7 | 80.4% |
| 0374 strongest | 8 | 1 | 9 | 80.4% |
| + independent tracks, strongest | 7 | 1 | 8 | 79.3% |
| Correct contributions only | 8 | 0 | 8 | 70.8% |
| Errors only | 6 | 1 | 7 | 73.7% |

The last two rows partition the numerator, leaving the full denominator.
Some errors may be actual voices in an incompletely marked group.
For the primary method, 99,999 colony, sex and triad preserving relabelings
give p = .00091 overall. The smaller colony alone gives p = .501.
Resampling dates puts the first choices at 4–10 and the change versus
strongest-only at −3 to +2. Including the second set of tracks trained
with natural context gives 7/16. Retaining all assignments from the
primary method gives 5/16.

At five proposals per hour, using the common 0385 scoring rule, the
new method gets **69/117** exact timed pairs (38/59 and 31/58) versus
64/117 for 0374. The difference is +4.3 percentage points, paired
95% date interval −5.4 to +12.8. Eighty proposals get the earlier
onset right. Two of the exact matches are short group marks and six
are true partner pairs. Average precision rises slightly from
.147/.173 to .154/.174. Neither planned criterion passes.

## Additional recordings

On [ten more dates](additional.json) the primary augmentation got
23/88 exact timed pairs compared with 21/88 at baseline (change
+2.3 points, paired date interval −7.2 to +8.0). Adding the
natural-context tracks as well got 28/88. The primary relationship
graph put a mate first for **four of 16** birds, versus five with
0374 and nine with marked participants. Error-only and confirmed
contributions each gave six, with the original full denominators.
Unconfirmed contributions include [unreviewed time](../0358-unheard-dates/).
The primary graph scored 81.2% against same-sex rivals but did not
pass the first-choice test (p = .137).

## Reproduction

After 0374 and 0385 run `support.py`, then `run.py`, using the 0374
analysis environment with one OpenMP thread. Repeat both commands
with `--additional` after their inputs are available. [Results](results.json)
include alternative budgets, dropping dates and agreement with the
full observer rankings. The development folds share training data
across colonies as explained in the plan.

**What changed.** Do not use a partner ranking to certify identity
recovery. The additional evidence did little to fix the smaller
colony. Keep both event-level precision and the error-only network
in any follow-up.
