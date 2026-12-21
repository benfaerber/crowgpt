# 0167 · What can we tell at 302 milliseconds?

In American Crow recordings the shape of the fade helped rank the chance
of another onset in the next specified window. The advantage did not
carry reliably to Common Ravens.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

On the same [0166](../0166-forecast-at-the-fade/README.md) starts, ask
if the next detection falls 100–350 ms after the decision. Give a
histogram gradient boosting model the prior opening interval, preceding
wait, current interval if known, level, rise and noise contrast. Add
drop from peak, recent level change, fraction near peak and time to
peak through frame 25, including raw support through 302 ms. Both
models use 80 iterations, nine leaves, 60 minimum samples per leaf
and learning rate .07. Fit on American Crow development recordists.

| Test | Decisions | Baseline → full AUC | Log loss gain in bits, 95% interval |
|---|---:|---:|---:|
| American Crow, first | 21,534 | .657 → .698 | .032 (.022 to .043) |
| Strong species evidence | 11,759 | .648 → .690 | .033 (.020 to .047) |
| No next onset yet | 19,850 | .655 → .684 | .023 (.012 to .035) |
| Separate 0138 event target | 14,259 | .606 → .643 | .024 (.011 to .036) |
| Second to third | 15,561 | .690 → .700 | .009 (−.001 to .018) |
| Common Raven, first | 10,504 | .642 → .625 | −.013 (−.031 to .004) |

Give equal weight to files within recordist, then recordists. Resample
recordists 5,000 times for log loss. Species and future event filters
apply after prediction. The 402 ms check gained .075 bits, but later
decisions can already include the next onset and shift the target.
Even the 302 ms test can include the start of an earlier-than-target
event, hence the explicit follow-up conditioning on no new onset yet.

**What changed.** Keep decay features for further American Crow timing
work. A gain on one detector does not identify a message or an intention.
