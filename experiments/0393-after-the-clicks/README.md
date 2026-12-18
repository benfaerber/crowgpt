# 0393 · Does the next whale start after one spectral category more often?

After a coda labeled **a**, a different whale began a coda in the next
two seconds 10.0% of the time, versus 3.9% after **i**. These categories
describe spectra measured on a tag. The matched comparison is small,
and the difference drops to 2.4 percentage points when we require
the same recent activity from another whale. **The test fails.**

[Plan](PLAN.md) · [Results](results.json) · [Alternative labels](alternate.json)

## Put two annotation tables together

The adjacent-coda table supplies 1,097 pairs and exactly 1,139
distinct labeled codas, with 1,055 consistent repeats. Every key
matches the focal animal in [0388](../0388-between-the-beats/).
Of 1,134 valid rows, 979 have another voice in that bout and 915
also have the required observation margin. The last onset by any
whale in the bout has to be at least two seconds after the focal
coda ends. The data still reflect selected bouts.

Only **273 calls in 25 bouts on eight dates** have both categories
under matching. Compare a with i in the same bout on the same tag
by the same animal and with the same conventional click-timing type.
Average over all a versus i combinations in each stratum, then over
strata within bout and bouts within date. Each date gets equal weight.
The raw counts 20/127 and 7/146 pool very different sample sizes.
The 830 possible contrasts reuse those same calls.

## Changes to the comparison

| Match and window | Codas | Bouts | After a | After i | Two-sided date p |
|---|---:|---:|---:|---:|---:|
| Two seconds after end | 273 | 25 | 10.0% | 3.9% | .125 |
| Two seconds from onset | 273 | 25 | 30.0% | 20.7% | .375 |
| Within 1 s either way from onset | 273 | 25 | 41.9% | 56.2% | .227 |
| Two seconds **before** onset | 278 | 25 | 23.0% | 46.8% | .117 |
| End window, duration within 100 ms | 206 | 22 | 14.7% | 3.1% | .0625 |
| End window, same prior activity | 205 | 20 | 6.3% | 4.0% | .375 |
| Both restrictions | 144 | 18 | 10.5% | 5.1% | .250 |

The primary difference is +6.2 points (95% date interval −0.4 to
+12.5). Rotating the two labels within each matched sequence gives
two-sided p = .081. There is a larger difference before the focal call.
The windows need slightly different samples to accommodate the margins.
A change from the previous focal coda's category gives 8.3% versus
12.3% for repeats. Without matching on timing type the original
difference shrinks to 2.6 points. The other choices are in the results.

The separate metadata table agrees on all 1,139 quality labels. Its
timing types agree in 1,053 cases. Switching to those types and excluding
noise gives 10.4% versus 3.9%. Using automatic spectral classes from
that table gives 12.8% versus 3.3% (date p = .0625). These checks
use the same voices and were added after the main test.

## How much could we miss?

Simulate independent binary outcomes on each eligible coda around the
stratum's observed rate. Bound the midpoint so the planted probability
difference fits, alternating which class has the advantage across
2,000 draws per effect. The two-sided date test detects a 10-point gap
in the correct direction 26% of the time, a 20-point gap 77% and a
30-point gap 95%. Real calls cluster. The simulations need not capture
that dependence and omit the other hurdles in the plan.

Run `run.py` and `alternate.py` in the 0388 environment with the
additional three spectral tables. No audio or playback is involved.

**What changed.** Keep spectral classes as descriptions. We have
little basis for assigning them a response function. The recordings
also cannot establish what acoustic differences reached other whales.
