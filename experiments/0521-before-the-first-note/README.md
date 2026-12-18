# 0521 · Can we tell who will call before the sound?

**No useful prediction in either pair.** Changes in the
12–23 Hz component of the body channels ending 50 ms
before a start gave 47.6% and 44.4% balanced accuracy.
The 60% target failed. This was a contest between two
animals given a known future onset.

[Plan](PLAN.md) · [Every window](results.json) · [During the call](../0518-heard-across-the-room/README.md)

### 297 starts after a pause

Use the two 0518 recordings. Start from confident named
transmitter marks. Anchor the comparison on the earliest
mark within 35 ms, including uncertain and room marks.
Omit nearly simultaneous starts by two birds and include
only the first mark within that tolerance. Require 600 ms
of recording history and 500 ms from the last offset of
any preceding mark. These restrictions reduce the upper
bounds of 128 and 186 to 116 and 181.

Filter forward only. On each sensor divide RMS in
[−200, −50) ms by RMS in [−450, −300) ms. Pick the
larger change. Count each bird equally. In the first pair
this worked 43/91 and 12/25 times. In the second it
worked 19/46 and 64/135 times. Conditional on counts of
labels within each clock minute, the exact upper tails
were .832 and .565. This calculation permutes labels
within blocks. It can miss dependencies within a bout.

| Change | Pair 1 | Pair 2 |
|---|---:|---:|
| 12–23 Hz | .476 | .444 |
| End 100 ms early | .463 | .516 |
| End 20 ms early | .504 | .426 |
| 1 s pause required | .528 | .412 |
| End 550 ms early, 1 s pause | .447 | .444 |
| 2–10 Hz | .429 | .549 |
| 25–50 Hz | .484 | .484 |
| 80–300 Hz | .573 | .476 |
| 700–3,200 Hz | .553 | .454 |
| Four antenna power changes | .502 | .523 |

For the last row use the RMS of first differences in
received log power, equally across antennas. Each frame
covers 512 samples and must be complete before the
boundary. The median near/far low-band ratios for the
caller and partner were .776 and .849 in the first file
and .821 and .841 in the second. Both can decline in an
interval selected to contain no marked vocalizations.
A tag responds to motion, signal tracking and reception
as well as vocal vibration. This test addresses a specific
rise on one channel, leaving other preparatory behavior
open.

Run `python run.py` with the files and packages of 0518.
Tests include changing all samples after the cutoff,
checking whole frames and comparing the conditional tail
to exhaustive enumeration.

**What changed.** Keep the 0518 sensor check tied to the
marked sound. Drop this advance predictor.
