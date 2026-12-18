# 0411 · Does the directional test transfer to worn sensors?

Before computing between-bird lags. A separate male and female
zebra finch share a cage. Each bird's starts were separately
marked using vibration sensors with manual correction. Use
all 6,524 marked vocalizations from all three annotated files.
The release, header and file bounds support 24,000 samples/s.
This is one dyad on one date, an acquisition check.

* Apply [0410](../0410-time-to-evidence/) unchanged. Require
  both directions to flag on the pooled files, preserving breaks.
  Report each file even with limited information.
* To control for day, bird, recording conditions and broad activity
  changes, re-pair files from the same day in each of the two
  derangements. Compare to the real alignments restricted to
  the same time intervals from the beginning of each file.
  Require neither artificial combination to flag both ways.
* Sensitivity only. Remove both members of any cross-side pair
  within 50 ms. Separately join starts on the same side separated
  by less than 100 ms into runs, retaining the first. Displace
  the female stream by each of ±5, ±10, ±20, ±40, ±80 seconds,
  dropping displaced starts outside the recording. No selection
  of windows or response thresholds. A unidirectional result is
  possible for a live dyad and does not identify a recording.

These are different limits on the earlier two-way result.
Check whether it survives a new collection method. Do not
infer direct causation or call meaning.
