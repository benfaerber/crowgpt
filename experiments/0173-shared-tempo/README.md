# 0173 · Does one timing curve fit every species?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

In 778 American Crow sequences with at least six calls, the first five
mean intervals were 498, 506, 521, 536 and 547 ms. Fit these as offsets
in milliseconds or as multiples of each sequence’s own average interval.
For each new prediction, use the observed prefix to estimate the pace.
Also freeze pace after interval two as a sensitivity check.

On 1,055 sequences from 311 held-out contributors, the proportional
model saved 1.26 ms relative to simply using the mean so far (95% range
−0.08 to 2.64). It lost 1.53 ms to the additive model (1.17 to 1.91).
Across 715 sequences of other species it lost 2.73 ms to the additive
model. Every target here is conditional on reaching six calls.

The shared direction of slowing is consistent with many mechanisms.
The observed curves offer little reason to infer a common oscillator.

**What changed.** Use a fixed increment as a baseline for timing forecasts. Keep speed normalization as a sensitivity analysis.
