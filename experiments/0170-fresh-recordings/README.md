# 0170 · Do the hidden boundary results replicate on fresh recordings?

**Inconclusive on the primary test.** The ordinary speedup rule
gave 60.9% (45.7–75.0%). Omitting edge calls gave 45.7% (28.2–63.4%).

[Plan](PLAN.md) · [Coverage](coverage.json) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

Exclude recording IDs and known file hashes present in 0138 and 0141.
Use the existing corpus only. Require a named recordist, target species
detection score ≥.5 somewhere and a local file. Select recordings over
300 s by metadata for the seven original species, and at least 20 s for
other species whose slugs end in crow, raven or jackdaw. Split into
nonoverlapping five-minute blocks with detector evidence ≥.3, discarding
blocks under seven seconds. Decode to 16 kHz mono. Match within block,
and cluster blocks by normalized contributor across species.

152 long and 822 additional recordings qualified. One long file gave
only 3.016 s of usable audio despite its duration metadata. Two
identical decoded blocks were discarded. This left 1,245 blocks from
971 distinct recordings. Different encodings of shared material and
different names for one recordist can remain.

| Hidden break comparison | Breaks | Recordists | Accuracy and 95% interval |
|---|---:|---:|---:|
| 0168 primary | 224 | 26 | 60.9% (45.7–75.0%) |
| 0169, omit both edges | 181 | 21 | 45.7% (28.2–63.4%) |
| Trailing pulses | 398 | 54 | 62.2% (53.2–71.0%) |
| Trailing pulses, omit both edges | 300 | 41 | 52.5% (42.2–62.8%) |

Only 14 contributors per stratum supplied primary cases, below the
planned 20. The primary analysis with contributors absent from the
previous caches had just four. The positive secondary detector result
cannot settle the primary comparison. Across 494 isolated 4+ trains
from 90 recordists in additional species the final interval exceeded
the opening by 67 ms on average (27–106), prompting 0171.

**What changed.** Retain the restart as a descriptive observation.
The simple first-to-last change has a better basis for comparison
across species than the masked boundary classifier.
