# 0249 · Repeated rattles often keep the same pace

In **41 of 50** recordings with two separate clear trains, the
larger pulse interval was within 10% of the smaller. Shuffling the
second intervals across files within each search cohort predicts 13.1
such matches. The prediction that the interval generally lengthens
inside a train did **not** replicate on the expanded set.

[Plan](PLAN.md) · [Results](results.json) · [Checks](checks.json) ·
[Blind marks](../0248-blind-rattle-search/README.md)

## Repeats in the same recording

Take one eligible file per contributor, first by numeric ID across
both cohorts. In the new search both the model peak and its disjoint
comparison have a clear mark. In the earlier search the original 0223
train and a separate 0248 model peak both qualify. Estimate each period
independently from the strongest common amplitude modulation across
two bands on that marked interval, with a 7–36 Hz grid in 0.125 Hz
steps and at least four cycles. A harmonic or interference can win.

| Sample | Pairs | Within 10% | Median excess of larger interval | Mean absolute log ratio | Shuffled mean |
|---|---:|---:|---:|---:|---:|
| New search | 23 | 18 | 2.4% | .077 | .367 |
| Earlier search | 27 | 23 | 2.9% | .084 | .257 |
| Combined | 50 | 41 | 2.6% | .081 | .308 |
| At least 5 s apart | 38 | 31 | 2.4% | .071 | .312 |
| At least 15 s apart | 10 | 9 | 2.2% | .044 | .232 |
| At least 30 s apart | 5 | 4 | 2.0% | .065 | .326 |

In the combined test no shuffle among 49,999 had an absolute log
difference as small (one sided p = .00002 with the observation
included). The median excess has a 95% contributor bootstrap interval
of 2.0–4.0% and the fraction within 10% an interval of 70–92%.
The 10% summary, time splits and other sensitivities are descriptive.
Separation of midpoints ranged from 0.9 to 140 s, median 8.2 s.
Among 35 contributors outside the earlier label set 28 paired within
10%. Requiring at least eight detected pulses on each side gives 25/29.

Check both directions for copied audio. Use up to 0.5 s at the
midpoint in 500–6,500 Hz and slide over the second mark plus 0.5 s
each side without reusing any of the first mark. All 100 self matches
exceeded .99999. The highest between-mark absolute waveform
correlation was .526, below the .65 screen. Edits, similar backgrounds
or a periodic mechanical source can remain. No speaker identity is
known. The data condition on clear repeats and a file chosen for high
rattle score. They say little about rates between calls in general.

## Change during a train

Use all 77 new independent-of-detected-links peaks. All gave a
modulation rate. Only 37 files from 34 contributors had ten or more
pulses in a single usable run. Use 2 ms band envelopes, subtract a
smoothed local baseline, pick peaks at least 20 ms apart and split
at unusual gaps as in the plan. The rule discards extreme intervals.
Average the first and last three interior gaps separately per file
and then per contributor. They changed from **48.42 to 48.94 ms**
(+0.52 ms, 95% bootstrap interval −1.61 to +2.47, 22/34 positive,
one-sided random sign p = .315). Repeating the extraction on reversed
audio gave −0.25 ms over 31 contributors. Causal filters and endpoint
effects change which cases pass.

Results depend on the peak picker. A lower prominence gave −1.14 ms,
a higher one +1.97. Using the lower band alone gave +1.76 and the
upper +0.68. On the subset with no possible multiple train the value
was +1.06. Among contributors outside the prior labels it was +2.01.
A split at the old detector's 50 ms boundary gave −0.39 for faster
runs and +3.76 for slower ones, with just eight contributors in the
latter group. The subsets were inspected together and can overlap.
These are leads for another sample. None rescues the main test.

Run `rhythm.py`, `run.py` and `diagnose.py` in the representation
BirdNET environment after 0248 with BLAS threads set to one.

**What changed.** Keep within-file pace as a way to associate candidate
repeats. Drop a general slowdown assumption. Separate the question of
who is rattling from the acoustics of a single recording.
