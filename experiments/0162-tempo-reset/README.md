# 0162 · The rhythm often restarts after a break

**The next sequence usually opened faster than the preceding one ended.**
This is a recurring pattern within recordings. The same individual
need not have produced both sequences.

[Plan](PLAN.md) · [Tests](results.json) · [Controls](check.json) · [Second detector](pulses.json) · [Reproduction](../0172-rhythm-direction/README.md)

Use two consecutive 0138 trains of four or more events with no intervening
detected event. Average pairs within file and files within recordist.
Resample recordists 5,000 times. All times are inter-onset intervals.

| Sample | Pairs | First → final → next first | Reduction in error using first vs final |
|---|---:|---:|---:|
| American Crow development | 688 | 480 → 554 → 487 ms | 48 ms (30–63) |
| American Crow test | 931 | 468 → 539 → 470 ms | 37 ms (21–53) |
| Test clean subset | 229 | 454 → 495 → 451 ms | 29 ms (17–42) |
| Common Raven | 491 | 511 → 573 → 500 ms | 40 ms (11–65) |

The test sample covers 422 recordings from 203 recordists. The next
opening was faster than the previous ending 74.8% of the time (70.2–79.2%,
ties split). The opening-to-opening absolute error was 90 ms, versus 127 ms
for repeating the final interval and 121 ms for a fixed 430 ms from
development. Correcting the last interval by the median development
slowdown for that length (pooling 8+) still left a 27 ms opening advantage.
This does not imply a memory of the last train. On 799 pairs with other
runs available, using the immediate predecessor saved 8 ms relative to
other starts in the file (−2 to +18). Dispersion also differed by position.

Inside longer sequences the equivalent comparison after the same number
of notes showed continued slowing. The difference
in changes was 99 ms (57–141). See 0168 for the forced-choice comparison.

Use 0143 trailing rises again, splitting when consecutive onsets are
more than 1.2 s apart. Require complete lookback, at least four events
in the first train, only two in the next, minimum interval 300 ms,
first-train range ≤10 dB and new pair within 8 dB. Across 3,228 test
transitions from 567 recordists, the drop was 36 ms (22–50) and using
the opening saved 19 ms (9–30). Both effects persisted at 950 and
1,500 ms splits. The 1.2 s development drop was less clear at 15 ms
(−2 to 33). Detector definitions change the sample and effect size.

**What changed.** Use the previous opening as a baseline when a new
sequence starts. Continuing the old ending tempo is a poor default.
