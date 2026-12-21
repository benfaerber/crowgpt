# 0166 · Would a fade-triggered forecast arrive in time?

The planned 10 dB rule barely improved on a fixed timer. Choosing
a shallower fade helped, and waiting for a deeper fade hurt.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0172-rhythm-direction/README.md)

On 0138 traces take 0143 rising edges after more than 1.2 s without
a detected pulse. Require 2.71 s of past audio and at least 1.4 s of
remaining envelope. Keep openings even when no further pulse arrives.
Use a second target at the second pulse when it follows within 1.1 s.
A rise can be confirmed at +142 ms. Trigger after three frames at least
10 dB down from the running peak, ending at frame 14 to 70, including
52 ms of raw support. Compare detections and fade time with truncated
envelopes on the first eligible opening per file. This is an offline
prefix check. Device buffering and compute latency are unmeasured.

Train a single delay for each rule on the development recordists,
scanning 108 to 958 ms after the decision in 10 ms steps. Score a hit
if the immediate next onset falls 260–1,100 ms from the anchor, is
within 100 ms of forecast and at least 100 ms after the decision.
Late triggers, no trigger and no target are misses. Average by file
then recordist. Test on 21,534 starts in 4,242 files by 1,283 recordists.

| Rule | Hit rate across all openings | Gain over timer, percentage points |
|---|---:|---:|
| Fixed at 410 ms | 32.1% | — |
| 7 dB fade plus 208 ms | 39.0% | +6.9 (5.0–8.8) |
| 10 dB fade plus 208 ms | 32.9% | +0.8 (−1.4 to +2.9) |
| 13 dB fade plus 208 ms | 24.5% | −7.6 (−9.9 to −5.2) |

The 10 dB rule triggered on 92.9% and hit 44.0% among continuations.
When a previous eligible opening interval was available, copying it
beat the 10 dB rule by 7.1 points. As a separate target, require a
0138 event within 100 ms of the anchor, then use its next event if
both last 140–800 ms. Among 14,259 matched anchors, the 10 dB rule
beat the timer by 5.4 points (2.9–7.7). This target uses different
timing and different selection. Shared sound and the minimum separation
between detections can create artificial predictability.

**What changed.** Do not promote the exploratory 7 dB result to a
validated live rule. Measure onset timing and warning time separately.
