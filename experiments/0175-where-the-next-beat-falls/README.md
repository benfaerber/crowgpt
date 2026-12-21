# 0175 · How accurately can we time the next call?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Fit eight linear coefficients to American Crow development sequences,
using a smoothed absolute error with 10 ms smoothing. Inputs describe
previous intervals only. Forecast intervals three through eight when
available. Each sequence contributes the average of its errors.

| Evaluation | Forecasts | Repeat latest | Prefix mean | Fixed trend | Learned |
|---|---:|---:|---:|---:|---:|
| American Crow | 7,009 | 104.7 | 102.7 | 97.6 | 90.3 |
| Cleaner subset | 1,889 | 47.2 | 50.9 | 41.7 | 40.0 |
| Rolling pulse check | 36,488 | 127.2 | 119.1 | 120.2 | 110.6 |
| 17 other species | 6,358 | 164.2 | 149.4 | 145.9 | 143.1 |

Values are mean absolute errors in milliseconds. The other-species set
contains 3,217 sequences, 1,680 recordings and 565 contributors.
Savings over repeating the latest interval averaged 21.1 ms (95% range
13.4 to 28.7). Against the prefix mean the gain was 6.3 ms (2.1 to
10.2). A simple trend already captures much of the improvement.

On held-out American Crows, the fraction within 50 ms fell from 51.1%
to 48.9%, while the fraction within 100 ms rose from 67.6% to 69.8%.
The rolling check requires three recent pulses of comparable level and
a following onset within 1.1 s. It drops the usual whole-sequence gate.
Neither evaluation scores silence or a missed continuation.

**What changed.** Use recent timing history to reduce large misses. Keep separate metrics for precision and stopping.
