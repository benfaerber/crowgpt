# 0174 · Do longer trains slow more?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Fit the absolute change from the first interval to the last as a
function of the number of steps between them. American Crow development
data gave 58.2 × (steps / 3)^0.375 ms. A fixed 60 ms or a constant
17.5 ms per step worked nearly as well. On 2,568 held-out sequences
of four to ten calls, the learned curve saved just 0.8 ms over 60 ms.

Compare 2,612 pairs of unequal length from the same recording, across
197 contributors. Longer sequences started 4.7 ms faster and accumulated
6.4 ms more slowing (95% range −21 to 32). The average change per step
was 14.3 ms smaller (5.8 to 24). A larger denominator can cause that
difference on its own. The change from interval one to three was also
29.9 ms smaller (about 4 to 59) with the denominator fixed.

Recordings may contain multiple birds. These comparisons use final
length, which would be unavailable during a live forecast.

**What changed.** Test an early change in tempo directly against continuation in 0177.
