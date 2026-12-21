# 0177 · Can drift predict how many calls remain?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

After four calls, use mean pace as a logistic baseline, then add
the third interval minus the first. Score the chance of a sixth call
among sequences known to reach five. Only the first three intervals
enter the model. In 1,699 held-out American Crow examples, adding
drift cost 0.0069 bits per example (gain −0.016 to 0.001). Within a
recording, matching the prefix mean to 50 ms, smaller drift identified
the longer sequence 49.2% of the time.

Predicting the immediately following call instead gave a small gain
of 0.0057 bits (−0.0005 to 0.0119). Some secondary subsets looked
better. None are reserved replication sets.

**What changed.** Keep timing and length forecasting separate. Early drift adds little reliable advance information about the end.
