# 0391 · Shared timing survives a steady-clock challenge

The 102 ms gain in [0390](../0390-phase-errors/) survives a stricter
comparison. Keep each whale on a straight, steady grid between its
first and last start, with its observed timing deviations. Shifting
where those deviations fall gives an average **24 ms** gain. In
**1.86%** of the randomizations, with plus-one correction, the gain
is at least as large as observed. Two independent steady beats are
a less convincing explanation for the association. Two whales reacting
to a common change of pace remain entirely plausible.

[Plan](PLAN.md) · [Results](results.json)

## Four checks

1. **Independent calculation.** [audit.py](audit.py) starts from the
   raw rows, uses integer times, explicitly pairs the middle calls of
   eligible triples, and measures the signed overlap between changes
   of period. This different calculation reproduces every date's number
   of comparisons, direction score and gain, including the extra date.
   Restricting the data to rows shared between two releases by tag,
   local voice, time and duration leaves 417 pairs in 96 bouts, +118 ms.
   These releases measure the same exchanges.
2. **A few large changes matter.** The ten largest gains account
   for 52.7% of the unweighted net gain. The entire pooled effect
   is +77 ms. Capping every signed comparison at ±250 ms gives
   +42 ms with dates and bouts balanced (95% date interval +17 to
   +68). Median bout +37 ms. 58/98 bouts are positive. Dropping
   any single bout leaves +82 to +122 ms.
3. **Different groups.** With equal weights per recorded social
   unit and per bout within unit, all five unit means are positive
   (+41 to +192 ms, mean +92 ms). Every unit omission leaves at
   least +67 ms. Keeping only the eight dates with ten or more
   eligible pairs gives +133 ms. These are small and potentially
   dependent samples.
4. **Hold average phase fixed.** Randomize the observations 19,999
   times for each reference below. Recompute anchors every time.
   The primary control rotates only the deviations of *interior*
   times from their straight grid, subject to keeping all periods
   between 2 and 8 seconds. Three-start trains cannot change.
   The alternatives preserve every period by cyclic rotation,
   then shift the resulting train to preserve the average time of
   the interior points. These can move endpoints across adjacent
   runs. The limited version restricts this shift to half a period.

| Control | Actual | Mean in control | Central 95% | One-sided p |
|---|---:|---:|---:|---:|
| Interior deviations | 102 ms | 24 ms | −47 to +97 | .0186 |
| Both trains can change, 406 pairs | 98 | 23 | −55 to +100 | .0272 |
| Keep periods and center | 102 | −5 | −85 to +74 | .0045 |
| Limit translation | 102 | 4 | −69 to +77 | .00445 |

This tests a particular random phase model. Deviation order need
not be exchangeable during slow changes of pace or in selected bouts.
The primary control creates about 358 comparisons on average versus
456 observed. A test that holds the actual near starts fixed would
ask a different question. These checks were planned after seeing the
initial result. They do not supply a new population.

Run `run.py` after 0390, or use `audit.py` by itself for the separate
stdlib-only calculation.

**What changed.** Keep the shared change in pace as a candidate
finding and report its sensitivity to large changes. A defensible
next check is whether the lengths of the click groups account for
the shared spacing between them.
