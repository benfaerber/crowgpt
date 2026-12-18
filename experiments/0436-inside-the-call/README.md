# 0436 · Compare the central 160 ms of similar rook calls

**54.2% vs 50% chance**, p = .672. Training and testing on
matched calls in separate colonies did not establish a reliable
way to distinguish the cases in [0435](../0435-recognizing-nest-calls/README.md).
We are asking which of two sounds was included in a study of
loud nest calls. Omission from the study does not establish
which behavior produced the comparison call.

[Plan](PLAN.md) · [Primary and controls](results.json) ·
[Matching checks](checks.json)

## Compare one female within one recording

Require the same strongest microphone, duration within 50 ms
and received level within 3 dB, keeping only calls at least
160 ms long. Cut 160 ms from the center. Every call's original
samples agree with the 0343 digest. Use the level-normalized
sound representation, normalized spectral summary and a third
block tracking changes in periodicity, frequency distribution
and energy. The autocorrelation maximum is a rough pitch cue.
A noisy sound can have an unreliable pitch estimate.

For each colony, train on matched differences in the **other**
colony with both selected and additional marked positives.
Standardize using the distinct training calls. Fit one logistic
direction with no intercept and C=10. Give calls in multiple
pairs multiple votes within bird, then weight birds equally.
Test on the selected cases against other calls, giving each
female with at least five distinct calls of each class equal
weight. The eighth had one comparison and missed it.

| Test input | Five females in A | Two in B | Equal female average |
|---|---:|---:|---:|
| Central 160 ms, all blocks | 49.9% | 65.2% | 54.2% |

The main analysis covered 1,861 comparisons, of which 1,349
came from one female in A. Reversing labels for each of the
eight birds as a unit, including in the fits where they were
training examples, gave 172 of 256 assignments at least as far
from half. Many calls share a setting. This sign comparison
assumes exchangeable individual directions of the effect.

| Sensitivity or control | Females | Average |
|---|---:|---:|
| Keep the eighth female | 8 | 47.5% |
| Spectrum and embedding | 7 | 55.3% |
| Spectral block | 7 | 47.7% |
| Pretrained embedding | 7 | 60.3% |
| Acoustic trajectories | 7 | 53.4% |
| Original full-clip inputs | 7 | 48.7% |
| Full duration and level | 7 | 53.9% |
| Background window | 7 | 51.4% |
| Require 25 ms and 1.5 dB | 6 | 52.4% |
| Test on other observer notes only | 5 | 51.6% |

## Why the promising 70% is unconvincing

Use the largest set of one-to-one matches with minimum total
normalized duration and level difference in both training
and testing. All seven females then exceeded half, with
69.95% average across 131 comparisons. This secondary test
gave p = .016 unadjusted. Applying the one-to-one rule only
to training gave 58.0% and only to testing gave 57.1%.

On the very same one-to-one matches, **duration and level
gave 72.8%**. Tightening both matching limits halved their
tolerances and reduced the full central sound result to 56.0%.
The additional notes gave 54.4%. Post hoc, repeating the sign
comparison for all 19 reported model and matching settings
gave a minimum Holm-adjusted p = .297. A narrower comparison
can still contain a systematic level difference, and matching
can change which calls dominate.

Run `python prepare.py`, `python run.py` and `python checks.py`
in the representation environment after 0343 and 0435.
The tests include a check against explicit case and negative
reversal examples in an independent logistic implementation.

## What changed

Keep duration and received level as separate baselines even
for matched calls. There is no case here for a field model
recognizing a nesting situation from a short call fragment alone.
