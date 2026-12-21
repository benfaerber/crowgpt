# Implementation choices before comparing labels

For each recording keep the strongest 24 0139 bursts within 90 s
for the generic crow presence check, ranking by peak band energy.
Reject a burst if the largest generic crow confidence is below .15
or below the largest other label. Use the six strongest remaining
bursts and repeat on without-gate and stricter subsets. Only for
the linked recording test, independently take the six loudest
manual spans over the original time extent. Do not require a match
between detected and manually located bursts. Keep every remaining
measurement in the local output for audits.

Use 16 kHz audio. To choose a core, slide 160 ms inside each span
to maximize 400–5000 Hz energy. Give short intervals equal zero
padding on both sides. Band-pass the source, taper at each edge,
normalize RMS and resample to 48 kHz for the frozen encoder.
The score for a recording is invariant to reordering the six
cores. For background, sample up to six disjoint 160 ms windows
near the 10th percentile of band energy over the 90 s region,
requiring no overlap with any proposed or known call. Avoid
digital silence. Keep the number of weak windows separate from
the number of calls. Count omissions explicitly.

Also compute fixed-shape spectral summaries and a small timing
description of each burst from its length, half-maximum width,
distance to nearest other burst, fraction of detected time in a
surrounding 3 s window, and number of nearby starts. Preserve
the reference timing for marked bursts and use detector timing
for automatic measurements. Quiet scores have no timing features.
