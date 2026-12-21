# 0187 · Recovering a quieter partner

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Use 0183's 201 training solos and the same 28 exchanges. Find local
peaks at least 8 dB over the 12th percentile, prominence 6 dB and
separation 270 ms. Trace back to an 8 dB rise and use up to 250 ms.
For the primary detector, accept peaks with a positive call-versus-quiet
score trained on solo summaries. Score the first and last accepted
events with the frozen voice model.

| Method | Both onsets found within 150 ms | Order right | Both names right |
|---|---:|---:|---:|
| Earlier loud events, outer thirds | 8/23 | 16/25 | 8/25 |
| Local peaks, no filter | 21/23 | 23/27 | 17/27 |
| Local peaks, call filter | 18/23 | 24/27 | 16/27 |
| Filtered outer thirds | 18/23 | 23/27 | 18/27 |

Onset recovery asks if the candidate list contains both starts.
It does not require the selected endpoints to coincide with them.
The filtered method ranked 11/11 Necklace-first and 13/16 Half
Dome-first cases correctly. One file had only one accepted event.
Six of 35 scorable same-date solos produced a false switch. See the
[paired comparison](../0195-same-exchanges/README.md) and
[listen to the errors](http://127.0.0.1:8180/).

These methods were developed after seeing results on these exchanges.
The 13 clearer cases are a subset.

**What changed.** Use local peaks as candidates for reviewing exchanges. The method still needs evidence that two birds are present before assigning an order.
