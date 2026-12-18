# 0532 · Can calibrating on other groups fix the delay?

The development sample in 0531 showed a persistent
discrepancy. In microphone pairs including the front or
ceiling channel, the average correlation frequently
peaks about 8–11 samples away from prediction. A clock
offset, incorrect positions, different sound paths or
reflections could each be responsible. This exploratory
step remains on the 256 development calls per group.

* In each held-out group, use only the other groups'
  clear calls (≥10 ms away on both sides, strict) to
  estimate nuisance parameters. In 500–10,000 Hz use
  the maximum of the **average** phase-only correlation
  curve around the expected delay per channel pair.
  Fit five additive offsets from those ten shifts by
  least squares with microphone zero as reference.
* Also fit positions, offsets or both to maximize
  training correlation, from broad to narrow smoothing
  of correlation vs delay. Evaluate exact, neighborhood
  and weighted scores at every candidate and report
  each cohort as well as the aggregate. Compare the
  nominal model, fixed offsets, a learned array and a
  no-audio chance score. Show the fitted positions in
  relation to nominal geometry. Check alternative
  frequencies, score sign and removing one microphone.
* These results inform an independent decision rule
  for the other 768 calls per cohort. The development
  results alone cannot validate a calibration. Learned
  changes can absorb other sources of error and cannot
  establish that a microphone was actually misplaced.
