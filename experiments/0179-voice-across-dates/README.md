# 0179 · What part of a call carries across dates?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Train on 167 pre-2026 solo recordings of Necklace and Half Dome and
compare 70 from 2026. Use 48 ms Hann windows at 10 ms steps, normalize
power between 250 and 5,000 Hz and retain the nine strongest interior
frames per event when available. Pool frame means and standard deviations
by the median across calls. Compare autocorrelation at lags 18–89,
the strongest-lag pitch proxy, and 19 broad bands of log power.

The planned lag profile scored 66.7% balanced accuracy, and the pitch
proxy 66.2%. The broad spectrum did best at 79.6% (70.5–88.0%).
The quiet spectrum reached 61.7%. Feature selection on this evaluation
makes the highest score exploratory. The named pair also differs in sex.

**What changed.** Freeze the broad spectrum and logistic classifier for a test on a different set of observer notes in 0180.
