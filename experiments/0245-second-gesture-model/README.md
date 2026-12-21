# 0245 · Do new cameras teach a similar sound?

The two visual training sets give **closely aligned sound contrasts**
when all paired intervals are included. The second contrast also gives
higher scores to human-labeled begging in the earlier evaluation files.
This repeats the training step on different videos. The audio test
files are the same 15 used in [0243](../0243-learn-from-gestures/README.md).
[Design](PLAN.md) · [Results](results.json)

Estimate the 0243 unit vector again using only 31 clips from 30
uploader groups in [0241](../0241-independent-displays/README.md).
None appeared in the first screen. Compare each group's display and
non-display averages on the unchanged 450 ms acoustic representation.
The two fitted directions have cosine .903. On randomly swapping
display versus comparison within training uploader, a cosine this
large occurred with Monte Carlo p = .00002 randomizing the first
set, .00008 randomizing the second. The cosine remains above .893
on leaving out any one uploader from either side. This agreement can
reflect generic changes in activity. Matching within 1 dB during
training drops cosine to .257 (respective p = .0056 and .045).

## Transfer without fitting on the sound labels

| Training | Mixed file rank | 95% interval | Win / tie / loss | Adjusted p |
|---|---:|---:|---:|---:|
| First set, earlier result | .809 | .657–.931 | 12 / 2 / 1 | .0034 |
| Second set | .748 | .564–.901 | 11 / 2 / 2 | .0234 |
| Second set, match level in training | .661 | .451–.851 | 10 / 0 / 5 | .0808 |
| Level alone | .562 | .334–.779 | 8 / 0 / 7 | — |

The two models on each deck form a separate family. Use the same
15 recordist-level sign flips and bootstrap as in 0243. The second
fit is less certain under a different null. In the separate
training-label reversal check, 6.7% of assignments ranked at least
as well on the test files (8.3% for matched training). The two
resamplings vary different sides of the experiment.

The second all-interval fit ranks .847 on the nine mixed files with
one caller marked at a time and .869 across 38 mixed recordists,
with 35 above chance. Against other sounds from the same marked
juvenile, rank .699 including all dates across 11 birds and seven
territories, .581 with dates fixed across six birds and five
territories. The latter is below level (.680). On Hooded Crows it
won five of eight matched comparisons. See the
[age and alignment audit](../0247-audit-the-labels/README.md).

## Transfer back to visible actions

| Train → test | Full rank | Within 1 dB |
|---|---:|---:|
| First → second | .820 | .582 |
| Second → first | .817 | .569 |
| First matched fit → second | .771 | .580 |
| Second matched fit → first | .810 | .605 |
| Human-reviewed audio → first | .799 | .609 |
| Human-reviewed audio → second | .826 | .617 |

The first screen informed retrieval for the second. Both use the
same reader and encoder. Cosines of the full contrasts with the
generic any-crow model (.432 and .447) are similar to those with
the reviewed begging model (.435 and .429). This is a reason to
test for more specific cues. Run `run.py` after 0241–0243 with the
representation BirdNET environment.

**What changed.** Retain the reproducible association between display
and sound. The weaker evidence after controlling level and individual
limits any claim to have isolated the sound of a request.
