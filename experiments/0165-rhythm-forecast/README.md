# 0165 · Forecast the second onset after hearing one caw

**First-call duration plus the previous opening improved retrospective
timing forecasts.** The offline detector has access to the whole recording.

[Plan](PLAN.md) · [Results](results.json) · [Timing budget](../0166-forecast-at-the-fade/README.md) · [Reproduction](../0172-rhythm-direction/README.md)

Use [0162](../0162-tempo-reset/README.md) with 688 development and
931 test transitions between adjacent trains of four or more events.
Fit linear forecasts minimizing smoothed absolute error in ms, with
10 ms smoothing, equal recordist weight and equal file weight within
recordist. Use the same weights on the 422 files from 203 test recordists.

| Rule | Mean absolute error | Within 50 ms | Within 100 ms |
|---|---:|---:|---:|
| Fixed from development | 122 | 24.6% | 45.9% |
| Copy previous last interval | 127 | 34.5% | 52.8% |
| Copy previous first interval | 90 | 58.5% | 70.7% |
| Regress on previous first interval | 87 | 53.5% | 69.9% |
| Current duration plus fixed 175 ms | 72 | 44.2% | 85.6% |
| Current duration plus previous first gap | 63 | 70.3% | 82.2% |
| Current and previous first durations plus previous first interval | 59 | 67.3% | 84.4% |

The last linear rule was 52 + 0.664 × prior interval + 1.069 × current
duration − 0.705 × prior duration. It saved 13.5 ms versus a fixed
post-call wait (95% interval 5.7–20.9), while the fixed wait did well
at the wider tolerance. Using only a prefix through 202 ms with previous
pace saved 2.5 ms over regression on previous pace (0.7–4.5).
The full three-variable rule saved 28.4 ms over previous pace regression
(19.5–38.0). For Common Ravens this last difference was uncertain at
4.5 ms (−7.1 to +18.2). These are comparisons among multiple models
using bootstrap intervals with fitted predictions fixed.

**What changed.** Use the simple post-call wait as a strong baseline.
Selection requires a second onset and successful retrospective endpoint
detection. Neither assumption is available to a live listener.
