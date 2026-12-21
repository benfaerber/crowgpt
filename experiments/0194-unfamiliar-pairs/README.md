# 0194 · Does a duet detector generalize to unfamiliar birds?

[Plan](PLAN.md) · [Results](results.json) · [Study index and reproduction](../0180-unseen-named-calls/README.md)

Evaluate five pairs in turn on all 71 duet and 295 solo clips
from 0188–0189. Remove both birds and every evaluation date from
each training set. Use local peaks with no learned filter. Compare
balanced logistic models of recording length, count, level variation
and gaps with models adding spectrum variation, maximum jump and
a two-segment contrast. Give each pair one vote.

| Inputs | Mean AUC | Mean balanced accuracy |
|---|---:|---:|
| Recording and level cues | 0.874 | 71.8% |
| Spectrum changes | 0.838 | 78.4% |
| Both | 0.859 | 74.9% |

Adding spectrum changes improved ranking for only one pair.
The combined model called 54 of 116 Necklace and Half Dome solos
duets. Two pairs had only two and three duets respectively. Matching
count, site, device and approximate duration left no comparison
for one pair. Recording decisions and surroundings can reveal the
presence of two birds. This is one observer's archive.

**What changed.** Use simple recording cues as a baseline. These data do not establish a reliable way to count speakers by their voices alone.
