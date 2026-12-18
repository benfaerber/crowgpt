# 0487 · What the chaffinch heard

**An earlier rain call picked the sparrowhawk over the carrion
crow in 10 of 20 territories**, with five reversals and five ties.
Counting ties as half gives 62.5%, two-sided sign p = .302.
The [planned](PLAN.md) comparison failed. The experiment also
used a blackbird as a control. Calling was less common in that
condition.

[Results](results.json) · [Analysis](rain_calls.py). Run
`python run.py` with NumPy and SciPy. The earlier open deposit and
the final data record agree byte for byte on all four tables.
Code checks the input hash. No coordinates are used for prediction.

## Keep visits without a response

In each territory, the experimenters located a singing male. On
separate visits they played each stimulus for up to five minutes
with increasing level. They stopped playback at the first rain
call and could observe for up to a further minute. Treat a visit
without a rain call as 360 seconds. Use the same deadline when
comparing two conditions. A bird can remain silent throughout.

| Before second | 60 | 120 | 180 | 240 | 300 | 360 | Mean s gained vs silence |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hawk | 1 | 3 | 5 | 8 | 9 | 10 | 93.7 |
| Crow | 0 | 1 | 3 | 5 | 6 | 8 | 52.3 |
| Blackbird | 0 | 0 | 1 | 2 | 2 | 2 | 17.8 |

These are cumulative counts out of 20, strictly before each
deadline. The last hawk response was at exactly 300 s. The last
two crow responses were at 357 and 358 s. Five territories had no
response anywhere, ten had one and five had two.

| Earlier response by first stimulus | First only | Second only | Both | Neither | Wins–losses | Sign p | Mean difference, s | Flip p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Hawk vs crow | 7 | 5 | 3 | 5 | 10–5 | .302 | +41.5 | .252 |
| Hawk vs control | 9 | 1 | 1 | 9 | 9–2 | .065 | +75.9 | .016 |
| Crow vs control | 7 | 1 | 1 | 11 | 8–1 | .039 | +34.5 | .102 |

Flip p compares the absolute sum of time differences to all
within-territory reversals. This assumes exchangeable visits
under the null. The controls are secondary checks. Simply
assigning the longest wait in the trio to blackbird, splitting
credit for ties, gives 48.3% versus one third under random
assignment. At 300 s, the paired scores are 60%, 65% and 62.5%
for the rows above.

## What changes on selected visits?

* Hawk was earlier by an average of 157 seconds **in the three
  territories with responses to both predators**. Two of three
  had a higher reported rate after the crow. Short remaining
  windows matter. Two of eight crow rates of 90 and 40 per
  minute were estimated from **two and three seconds** respectively.
  All other response trials had a full minute for counting.
* Across 20 territories, take all within-territory visit pairs,
  order by ambient noise, measure seconds earlier on the louder
  visit and give territories equal weight. Result **−0.57 s**.
  Require responses on both visits and this becomes **+123.8 s**
  in just five territories. All five are positive. These are
  uncontrolled comparisons across stimuli. Conditioning on
  responses can give a very different picture.
* Holding observed female visibility fixed leaves 11 hawk vs
  crow comparisons (68.2%), 15 hawk vs control (70%) and just
  eight crow vs control (50%). Female visibility could change
  during the trial.
* One trial is dated August where the report gives May for all.
  It falls on the same day number as the two other visits. We
  left the date as recorded and excluded this territory from
  the visit-order check. Omitting the territory gave 60.5% on
  the primary comparison. When hawk was played first the score
  was 66.7% in nine territories and when second 55% in ten.

The direction was suggested by the original study. Its fitted
models used explanatory variables and timing. This reanalysis
asks whether a single simple rule works given a pair of visits.
Birds were unmarked. The same territories provide the comparisons,
and only a handful of different predator recordings were used.

## What changed

A first-call deadline alone gives weak evidence for predator
identity here. Keep the absent responses and the duration of the
post-call measurement in any interpretation. The contrast between
seven responses in eight crow visits with a visible female and
one in twelve without one suggests checking the audience effect
within territories and across experiments.
