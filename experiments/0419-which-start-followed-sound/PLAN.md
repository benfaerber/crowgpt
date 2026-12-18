# 0419 · Which of this bird's two starts followed a sound?

Turn the 0418 test around. Two starts from **the same bird**
at similar times, one following a scheduled playback and the
other an empty slot. Given their delays, can an earlier profile
of this bird decide which slot was occupied better than a
general profile? This is a within-listener test. Prior work
here examined reply timing, identification, schedules and
comparisons between listeners on these recordings.

* Consider every listener in the 13 random-interval recordings
  with good 0406 reconstructions. No second listener is needed.
  Use the individual schedules with the 0418 quiet, coverage,
  other-sound, and first-start rules. One predicted sound or
  none, delays at 100–800 ms. Discard slots without a qualifying
  start. Give the two delays to the classifier in unknown order.
* Each possible pair of a sound and an empty slot with an
  eligible start in the same 30-minute block, session and day
  is a trial. Choose the delay in the more probable bin under
  the listener's older live profile, 0417 smoothing and bins.
  Give ties half credit. Compare with using the unweighted
  mean of the other 20 birds' reference distributions, and
  simply choosing the shorter delay. No parameter fitting.
  Average each block separately, weighting blocks by the
  reciprocal sum of reciprocal sound and silent counts in
  each session. Average sessions per bird then birds equally.
* Seek ≥60% with the individual profile, a gain of ≥2 points
  over the mean profile, and upper sign-flip p ≤ .05 for the
  paired gain across at least eight birds. Report any losses
  against the shorter-delay rule and every bird's gain.
  Also compare by assigning whole references among represented
  birds with their corresponding 20-bird profiles (99,999
  shuffles). Repeated schedules limit independence.
* Repeat with 5-minute and 90-second blocks, local detector
  confirmation, 25 and 100 ms bins, ignoring delays below
  200 and below 250 ms, each grid period and halves. Compare
  empty slots against each other by fair coin label, use the
  preceding quiet region shifted back to 3 s before each
  slot (move all listener tests, including listener silence,
  keeping predicted exposures fixed), and test with no preceding
  listener-silence requirement. Check the calculations directly
  with all pairs on a small example.

No conclusion about whether any individual call was an intended
reply. This is conditional on observing a start in both windows.
The rate difference alone cannot solve this task. Differences in
detection during playback could make some delays more informative.
