# 0224 · Does one rule predict timing at both speeds?

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0228-hear-the-rattle/README.md)

No. Predict gaps 3–8 from preceding gaps only, conditional on another
detected pulse. Fit a fractional adjustment to the mean using elapsed
count, recent gaps and a constant. The caw model was learned on 0173
American Crow training sequences. The rattle model used 26 development
rattles. All errors below are mean absolute errors in milliseconds,
averaged within sequence, file and date or contributor.

| Test | Forecasts | Last gap | Mean | Recent average | Caw model | Rattle model |
|---|---:|---:|---:|---:|---:|---:|
| American Crow caws | 7,009 | 104.68 | 102.69 | 99.82 | 96.70 | 99.83 |
| Reserved Hooded Crow rattles | 246 | 1.87 | 1.74 | 1.59 | 3.12 | 1.89 |
| Marked American Crow rattles | 222 | 3.42 | 3.41 | 3.08 | 3.71 | 3.24 |
| Additional clear candidates | 330 | 2.99 | 2.86 | 2.66 | 3.40 | 2.81 |

Against the mean, the caw rule added 1.38 ms of error on reserved
Hooded Crow dates (95% interval 1.11–1.59). Excluding every caw
training contributor and file in the archive check still gave 0.54 ms
more error (0.10–0.91). The recent average discounts each earlier gap
by a factor of 0.65. A small forecast error in highly regular selected
trains does not establish real-time detection or stopping prediction.

**What changed.** Use separate timing calibrations. Keep the inexpensive
recent average as a baseline for the fast pulses.
