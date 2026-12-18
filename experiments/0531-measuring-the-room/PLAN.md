# 0531 · Measuring the room

For each clip, which bird in view best explains the
differences between five microphones? Use the first 256
available names per cohort in the fixed hash order of
0525. This is a development set of 768 calls. Reserve
the other 768 per cohort for transfer. Use the original
main-table labels for all scoring. Examine sensitivity
to the 0524 clear filter. Never replace missing sound
with zeros.

* Use the five nominal microphone positions and middle
  video frame beak coordinates in mm and speed of sound
  343 m/s. At 24,414 Hz each sample is about 14 mm.
  For each pair of microphones, compare the phase
  correlation over the complete clip at the expected
  differential travel time for each candidate. Average
  across pairs and select the highest score. Use the
  real signed score at the predicted delay. Check the
  sign with synthetic multichannel delays. No body
  channels in the score.
* Show phase-only and partially whitened comparisons,
  multiple frequency bands and performance for all five
  and first four microphones. Compare nearest bird to
  the loudest microphone. Examine the observed vs
  expected lag on labeled clips and look for systematic
  errors. Any improvements chosen with these results
  require an independent test.
* This is a diagnostic on one setup. It is not an
  official benchmark run. Monitor each cohort and bird,
  bias from unequal calling, cluttered intervals and
  physical spacing. Glass, echoes, microphone offsets
  and beak tracking can make a point-source model fail.
