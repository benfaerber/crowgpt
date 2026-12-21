# 0152 · What can a listener predict from rhythm?

**A regular opening gives a useful estimate of the next beat if the
bird continues. It gives a modest clue to the total number of caws.**
This is information available in a recording. We cannot tell whether
the listener uses it.

[Listen to the exchanges](http://127.0.0.1:8150/) · [Plan](PLAN.md) · [Named birds](results.json) · [Timing check](check.json) · [Entry test](../0150-when-does-the-partner-enter/README.md)

## The two named Hooded Crows

Start with 236 solo recordings of Necklace and Half Dome from 0139,
each with 2–5 detected notes. Train separately for each individual,
leaving out the whole recording date. Use only completed inter-onset
intervals up to the indicated onset. All onsets were measured after the
fact. Selection, segmentation and the count restriction use the full clip.

For the total count use standardized logistic regression with C=.1
against the frequency of each remaining possibility for this bird at
this position. For timing simply repeat the most recent interval.
Compare with the bird's median interval at the same position on other
dates. Timing scores are conditional on the next onset existing.

| Onsets heard | Exact count vs usual count | Log score gain in bits | Next within 100 ms vs usual interval | Median absolute error |
|---|---:|---:|---:|---:|
| 2 | 105 vs 96 of 236 | +.081 | 189 vs 151 of 194 | 30 ms |
| 3 | 106 vs 96 of 194 | −.146 | 97 vs 86 of 98 | 20 ms |
| 4 | 72 vs 72 of 98 | −.006 | 25 vs 22 of 26 | 20 ms |

The first count forecast gains .030 to .131 bits in a 95% bootstrap
interval based on 5,000 draws of recording dates. We resample scored
rows by date, holding fitted forecasts fixed. The exact-count improvement
comes from Half Dome (43 vs 34 of 90). Necklace ties at 62 of 146.
For the third onset, both birds benefit from rhythm on timing. Necklace
reaches 116 vs 100 of 119, Half Dome 73 vs 51 of 75. The models and
thresholds are exploratory and the two birds are not a population sample.

One Necklace recording includes a 13.41 s gap between two pairs. It
makes the third-onset count model badly overconfident and raises the
mean absolute timing error. The full primary analysis retains it.
Removing recordings with any onset interval above 1.5 s excludes just
this one. Count gains become +.087, +.051 and −.016 bits. Mean absolute
timing errors change from 96, 154 and 29 ms to 32, 28 and 29 ms.

## Transfer to the pair exchanges

Forecast the 0150 named pair with models trained only on solos from
other dates. The labels supply the presumed caller. Require B to have
remained silent at the forecast time. Exact count after two was 5/15
vs 3/15. The gain was .048 bits (date interval −.122 to .191). Where a
third call occurred, repeating the opening interval got 13/13 within
100 ms vs 12/13. The visual timing marks have limited precision.

In clip 12 the interval after the fourth onset projects another note at
3.04 s. It arrives at approximately 3.09 s. The model estimated a 24%
probability that it would come at all. The observer identified the
partner as joining in around this exchange. Her estimated entry at
2.85 s is from the acoustic marks. See 0150 for the three quick replies
before a hypothetical next beat.

## How far does the timing rule travel?

On the 0147 American Crow test set use the training median at each
position across birds. Give every test recordist equal weight and
resample recordists 3,000 times. These are automatically detected pulses,
with no guarantee that all belong to the same individual.

| Forecast | Sequences | Within 100 ms vs median rule | Mean absolute error reduction, 95% interval |
|---|---:|---:|---:|
| Third | 4,253 | 60.4% vs 44.6% | 16.7 ms (8.5–24.5) |
| Fourth | 2,773 | 69.5% vs 50.0% | 30.7 ms (22.5–38.8) |
| Fifth | 1,699 | 67.1% vs 45.6% | 26.3 ms (15.5–36.7) |

Detecting the end is harder. We tried waiting to the training 95th
percentile of the interval, or repeating the most recent interval and
adding the 95th percentile of forecast residuals. After caw two this
second rule cut false stops from 5.3% to 4.7% among continuing runs,
but on true stops it waited 925 ms on average vs 830 ms. After three
the waits were 833 vs 830 ms and false stops rose to 7.3% vs 6.0%.
After four it saved 28 ms. This assumes perfect knowledge of the last
onset and measures time from onset. It is a diagnostic using preselected
runs. A single fixed delay still competes well.

## Reproduce

Run after 0139, 0147 and the fixed 0150 marks.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0152-listeners-clock
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$py" "$d/run.py"
"$py" "$d/clock_check.py"
```

**What changed.** Use the projected next beat as a timing reference
in the listening report. Keep it separate from the probability of
another caw. There is no basis yet for a general rhythm-based stop
detector or a claim of listener count prediction.
