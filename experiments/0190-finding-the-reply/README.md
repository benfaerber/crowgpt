# 0190 · Finding the first reply without turn marks

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Train the call filter on 178 pair solos outside all 0150 dates.
Search every recording with a resolved mark. Pick one predicted
entry per file without supplying times, identity or number of calls.
Treat a miss or lack of candidates as an error. Score within 150 ms.

| Choice | Named pair | Additional | Total |
|---|---:|---:|---:|
| Largest adjacent spectrum jump | 12/23 | 17/33 | 29/56 |
| Largest level jump | 13/23 | 17/33 | 30/56 |
| Longest gap | 11/23 | 14/33 | 25/56 |
| Largest caller-score jump | 13/23 | 13/33 | 26/56 |
| Best two-segment mean spectrum fit | 16/23 | 17/33 | 33/56 |
| Any eligible candidate | 19/23 | 21/33 | 40/56 |

Uniform choice among available transitions gives 8.5 expected hits.
The primary adjacent jump missed all five overlaps or near-boundaries.
Removing the filter raised the candidate ceiling to 47, with 29 hits
for the primary rule. Eight of the original 64 files lacked a resolved
mark. The 0150 analyst used spectrograms to identify the boundary.

**What changed.** Treat timing as a separate problem from caller order. Many plausible changes in one file can be larger than the actual handoff.
