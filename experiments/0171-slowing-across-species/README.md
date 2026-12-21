# 0171 · The slowdown extends to other species

**In the additional recordings, 11 of 12 species with five or more
recordists leaned toward longer intervals at the end.** Individual
species vary in precision. Counting directions does not mean every
species separately cleared a statistical test.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

Follow up [0170](../0170-fresh-recordings/README.md) with a test of
direction. Take sequences of at least four events. Score one for a longer
final than opening interval, zero for shorter and half for equal. Average
within block, within contributor and then equally over eligible species.
Use 5,000 exponential-weight bootstrap draws over recordists, sharing
weights across species. Keep the species list fixed. This estimates
recordist uncertainty conditional on the sampled taxa. It does not
account for relatedness or sampling uncertainty across taxa.

| Sample | Species | Runs | Recordists | Slower, 95% interval |
|---|---:|---:|---:|---:|
| Additional, all represented species | 21 | 494 | 90 | 68.8% (63.6–73.7%) |
| At least five contributors | 12 | 464 | 86 | 67.0% (59.9–73.9%) |
| Same, compare interval three to one | 12 | 464 | 86 | 68.3% (60.7–75.0%) |
| Trailing detector, five or more | 16 | 1,109 | 122 | 64.9% (58.8–70.7%) |
| Also species evidence ≥.5 at every pulse | 14 | 808 | 101 | 65.3% (58.3–71.7%) |
| Original six species excluding American Crow | 6 | 2,984 | 550 | 71.9% (67.8–75.7%) |

At the five-contributor threshold in additional material, mean slowing
was 69.5 ms (33.1–104.9). The increase comprised 48.3 ms more quiet
between events and 21.2 ms more preceding sound. The direction score was
68.0% at event midpoints, 70.4% at offsets and 67.5% at half-height
rising edges. Inter-onset time includes a call and its following gap.

The first detector on the subset of previously unseen contributor names
gave only 54.8% (45.3–64.3%) across 111 trains from 11 species without
the five-person threshold. The second gave 60.6% (54.4–66.6%) across
376 trains from 14 species. Previously recorded contributors, shared
conditions and the event gate may matter. Species are inferred from
archive tags and local evidence windows. Neither guarantees each pulse
is from that species. No inference about a universal law is warranted.

**What changed.** Make the first-to-last interval contrast a baseline
across the archive and test whether middle calls also carry the pattern.
