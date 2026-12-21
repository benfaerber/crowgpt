# 0143 · Forecasting quiet from an incomplete sequence

**A small forecasting gain for fixed pauses, sensitive to how a pause is
defined.** The analysis uses the same archive as 0138 and 0141. It asks
whether the retrospective pattern is usable with limited information.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0146-field-check/FINDINGS.md)

Use the 0138 energy trace. Detect a sustained rise above a trailing noise
estimate and a recent trough, enforcing a 260 ms refractory period.
Evaluate the third and later pulses following two intervals of 300–1,100 ms
with levels spanning at most 10 dB. No complete sequence selection. Require
2.1 seconds of remaining recording to avoid censored responses. The
recordings have species evidence somewhere. Individual pulses may be other
sounds. The decision uses envelope samples through onset +90 ms, nominal
raw frame support through +142 ms. The 160 ms budget is an offline
simulation. Truncation at the decision reproduced features in 1,129
prefix checks on precomputed traces. Device latency was not measured.

Fit recordist-weighted logistic forecasts on 36,916 American Crow pulses.
Both models get ordinal, earlier tempo, level and rise. The second also
gets the latest interval and transformations of its change. Compare
forecasts on 46,483 pulses in 3,634 files from 1,154 held-out recordists.
34.4% had no further detected pulse by 1.3 seconds from onset.

| Predictor | AUC | Mean log loss, bits | Brier |
|---|---:|---:|---:|
| Constant development rate | .500 | .930 | — |
| Earlier pace, ordinal and level | .621 | .897 | .216 |
| Also latest interval | .637 | .890 | .214 |

The gain was **.0068 bits per prediction** (recordist bootstrap .0022–.0113,
Holm p=.0034). For two candidate pulses at the same ordinal in one file,
the one with more slowing preceded quiet 55.9% of the time (53.6–58.2%,
676 recordists, Holm p=.0001). Same-file comparisons exclude the pooled
10+ ordinal. Sign randomization and intervals follow 0138.

On 6,457 mixed-corvid video pulses AUC rose .603 to .636, and on 3,534
recovered American Crow pulses .626 to .644. In the main test, extending
the horizon to 1.75 seconds or relaxing the future detector retained a
gain. Using 1.8 times the latest interval reversed it to **−.0067 bits**
and reduced the simple ranking to 50.6%. This last target depends
mathematically on the predictor. These are frozen predictions evaluated
against changed outcomes, with no retraining.

## What changed

Timing can improve short fixed-horizon forecasts slightly. Do not use
the detector to trigger playback or infer conversational turns.
