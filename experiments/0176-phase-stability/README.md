# 0176 · Does the timing snap back to a regular beat?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Estimate how often consecutive deviations cancel. For 1,699 held-out
sequences of at least five calls, the mean squared centered sum of
two consecutive intervals exceeded the expectation after shuffling
the same intervals by 2,771 ms² (95% range 1,776 to 3,907). Slowing
alone can make neighboring intervals similar.

For four intervals a, b, c, d use
`[4(a−b)(c−d) − (a−c)(b−d)] / 5`. Linear drift cancels.
Under independent interval noise plus independent timestamp jitter
with common variance, its expectation equals the jitter variance.
The script verifies that property on four simulations. It can also
respond to other serial structure. The observed estimate was 212 ms²
(−857 to 1,367), with no stable positive result across timestamp
definitions. This cannot separate biological jitter from marking error.

**What changed.** There is insufficient evidence to add active beat correction to the model.
