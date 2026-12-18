# 0367 · Does the next bird time its call to the start or the finish?

**These data can't tell the two apart.** The next caller seemed to
come in later after longer calls in 65.3% of comparisons. Restricting
the comparison to cases where either duration fits either interval
puts that number at **50.0%**. The predictive difference between the
two clocks was also very small.

[Plan](PLAN.md) · [Results](results.json) ·
[Who came in next?](../0351-who-comes-next/README.md)

## Why the adjustment matters

Imagine a 150 ms call followed by a new caller 300 ms after the start.
Compare a 500 ms call followed by another caller 700 ms after the
start. Only one assignment works with a 50 ms minimum gap. The second
call could never have lasted 500 ms in the first example. Counting
the observation as evidence that longer calls delay the next bird
would be misleading.

For each consecutive pair of calls from different named birds let
D be the first duration, G the gap and L = D + G the time between
starts. Both calls must be 80–1,250 ms, separated from all other
marks, with G ≥ 50 ms and L ≤ 2 s. All **1,141** selected pairs come
from 28 dates. Compare only observations of the same ordered pair of
birds in the same file, with first durations differing by at least 50 ms.

| Independence being tested | Calls compared by | Before checking both assignments | After | Date interval | Two-sided p |
|---|---|---:|---:|---:|---:|
| D and L, start clock | Longer duration with later start | 65.3% | 50.0% | 44.7–55.1% | .999 |
| D and G, finish clock | Longer duration with longer gap | 48.3% | 50.3% | 41.8–57.2% | .908 |

For the first test, both durations must fit even the shorter start
interval, leaving 50 ms. For the second, the longer duration plus
the longer gap must fit in two seconds. To generate the null, assign
durations in order of tightest constraint first. The number of
available choices at each step is fixed independent of the earlier
choices. Uniform draws then give all feasible assignments the same
probability. Recompute which comparisons are possible for each of
9,999 draws. Both Holm-adjusted p values are 1.

The start test used 546 comparisons from 440 eligible exchanges,
73 directed pairs and 18 dates. The finish test used 741 from 520,
82 directed pairs and 19 dates. Both included all 22 birds. Each
comparison has weight 1/(n−1) where n is the number of exchanges for
that directed pair and file. Calls can recur. Neither permutation
models finer changes of behaviour within a recording.

## Which predicts better on an unseen date?

Fit a smooth probability distribution in 10 ms steps anchored at a
fraction of the way through the first call. The two endpoints are
start and finish. Normalize over the **same permitted gaps** at the
observed first duration for every model. Each log density uses a cubic
spline with knots every 50 ms, a second-difference penalty and the
same weak ridge term. Train within colony excluding the whole date.

| Origin as a share of first duration | Improvement over start, bits per exchange | 95% date interval |
|---|---:|---:|
| 25% | +.005 | −.005 to +.013 |
| 50% | +.011 | −.005 to +.021 |
| 75% | +.010 | −.008 to +.024 |
| **100% (finish)** | **+.006** | **−.021 to +.029** |

Finish won on 11 of 28 dates. Mean gains were +.006 in A and +.009
in B. Training on the other colony alone gave +.026 (−.018 to +.062).
All intervals resample dates within colony 20,000 times with model
scores fixed. No model met the planned preference rule.

The clocks can be genuinely indistinguishable. For an exponential
waiting-time density, shifting the origin multiplies every allowed
probability by the same constant for a given first duration. The
constant cancels in normalization. A test in this folder checks that
identity numerically.

## Positive controls and sensitivities

For 300 artificial observations with a peak relative to the **start**,
the naive score was 65.4%, close to the real result. The corrected
score was 48.6%. The finish null failed at p = .001 and the predictive
score favoured start by .318 bits. With an imposed **finish** peak,
the start null failed at p = .001 and finish won by .413 bits. Under
uniform times neither was rejected. These are checks with strong
effects and do not demonstrate power for small ones.

| Other selections | Exchanges | Start rank | Finish rank | Finish gain, bits |
|---|---:|---:|---:|---:|
| Mates | 285 | 43.5% | 53.0% | +.021 |
| Others | 856 | 52.7% | 49.1% | +.002 |
| Same bird twice | 3,458 | 54.1% | 48.2% | +.060 |
| Reverse time, using second duration | 1,141 | 47.3% | 48.0% | −.007 |
| No minimum gap | 1,293 | 50.8% | 49.3% | +.012 |
| At least 100 ms | 1,017 | 49.6% | 51.7% | +.006 |
| Separate returning birds in 2021 | 298 | 44.4% | 41.4% | +.143 |

The gain in same-bird repeats had interval +.011 to +.105. The
additional year's gain had interval +.026 to +.155. The latter
uses returning birds with one very heavily sampled date. Secondary
patterns are not confirmations of a clock in exchanges between
different birds.

## Reproduce

Use 0340's timed labels. All tests use synthetic examples.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0367-start-or-finish
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** Retain only duration comparisons in which both
assignments could have been observed. A relationship in timing can
be real even when its anchor is unresolved.
