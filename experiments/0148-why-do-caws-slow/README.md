# 0148 · Where does the slowdown come from?

**The largest contribution is the gap between caws.** For the held-out
American Crow recordings, a typical step through a sequence added 23 ms
to the interval between successive onsets. The measured sound shortened
by 6 ms while the gap that followed it increased by 29 ms.

[Plan](PLAN.md) · [Results](results.json) · [Rest checks](audit.json) · [Reproduction](../0147-how-early-is-count-predictable/README.md)

## Timing and received level

Take 2,773 runs of four or more events from 519 test recordists. Fit a
linear slope within each run against consecutive positions and average
within each recordist before pooling equally. The interval between two
onsets equals the duration of the preceding event plus the gap between
events. Use those same positions for both terms. Levels use every event.
This whole-run slope differs from the last-step difference in 0141.

| Per-step change | Estimate | 95% recordist bootstrap interval |
|---|---:|---:|
| Onset interval | +22.6 ms | +18.1 to +27.1 |
| Event duration | −6.0 ms | −9.2 to −2.8 |
| Subsequent gap | +28.6 ms | +25.3 to +32.0 |
| Width within 6 dB of local peak | −6.0 ms | −8.0 to −3.9 |
| Peak patch level | +0.017 dB | −0.028 to +0.063 |

The first-to-second change averaged +0.50 dB and the last step −0.32 dB.
The overall slope is consistent with zero. Restricting to the 1,364
runs with a nonnegative level slope gave **+22.8 ms** of slowing per
step (17.5–28.4). In 992 spectrally similar and regular runs with
strong species evidence and quiet flanks, gaps grew by 22.5 ms.
The additional 177 American Crow runs and 259 video runs showed
gap increases of 34.1 and 18.6 ms respectively. For named Hooded Crows,
clips can contain more than one burst and use a different segmentation
rule. Treat those slopes in the results file as descriptive only.

## Tests of simple fatigue predictions

Within a recording, compare runs of the same length. For rest, both
must have an earlier detected event in the file, and the preceding
quiet intervals must differ by at least one second. A measured gap is
time below a detector threshold. It may contain other sounds. The two
runs need not be from the same bird.

| Main comparison | Estimate | Holm p |
|---|---:|---:|
| Overall level slope | +0.017 dB per step | .962 |
| Slowing after longer preceding quiet minus shorter | +12.1 ms per step | .0256 |
| Slowing in run with greater level decline minus lesser | −0.23 ms per step | .962 |

The prior-quiet result was opposite the proposed prediction. In 667 pairs
from 127 recordists, the run after more quiet started 22.7 ms faster and
slowed more (95% interval for extra slowing +3.1 to +21.1 ms). The
following-quiet comparison gave +2.9 ms (−7.7 to +14.5). The level
comparison covered 1,075 pairs and 167 recordists (−8.2 to +7.5 ms).
Intervals and sign randomization follow 0138. Holm covers three tests.

In post-hoc checks, matching initial pace to within 50 ms gave +13.6 ms
per step. Using only clean pairs gave +3.8 ms (−2.4 to +9.7). Removing
the opening interval from the slope gave +9.3 ms (−9.1 to +28.7) on
all pairs. In the development half the main effect was +3.7 ms (−8.1
to +15.0). The evidence for a reproducible rest effect is limited.

## What changed

A steady decline in received amplitude is insufficient to explain this
pattern. Keep respiratory recovery, effort regulation, movement and changes
of caller as possible mechanisms. Neither airflow nor lung volume was
measured. The clearest target for further analysis is inter-caw silence.
