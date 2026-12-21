# 0192 · Could level and ambient noise explain the handoff?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Replace the reply with the penultimate opening call. If the observed
reply is quieter, attenuate the copied call and add a quiet 250 ms
segment of the same recording. Scale the mixture to the reply’s peak
smoothed power. Compare both the replacement and the observed reply
to the final opening call. For a louder target, scaling leaves the
normalized spectrum nearly unchanged.

Across the 50 eligible cases from 0191, median spectral distance
was 9.18 for the observed reply and 4.13 for the replacement. The
real change was larger in 49/50, including 30/31 quieter replies
and 19/19 louder ones. The mean difference was 5.14 (95% range
4.23–5.94 over dates). A background sample near the 20th percentile
gave 50/50.

The simulation cannot reproduce a different call type, echo, changing
orientation, spectral filtering with distance or an observer selecting
an obvious change. The selected real calls also differ naturally
from the copied note.

**What changed.** Simple scaling and additive background explain part of the change. Keep the result as a conditional acoustic observation.
