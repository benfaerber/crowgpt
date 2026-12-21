# 0135 · Can silent video time a caw?

Written after single-still screening, before reading the silent sequences or
scoring. A feasibility study conditional on audio-selected single-bird shots.

* Prefer a previously unused recording per uploader from the 0126/0130
  timestamps outside the 0132 and 0133 study clips. Supplement with earlier
  0132 single-bird recordings from other uploader groups. Require an indexed
  corvid-like track with a short side of at least 50 pixels, a whole
  100–600 ms call and room for the video window. Prefer larger, less
  crowded candidates. Use one event per uploader. Report the previously
  unused recordings separately. Uploader keys do not exclude reposts.
* Decode 51 grayscale frames at 25 samples/s in a fixed crop. Put the
  audio midpoint at a hidden uniform random frame from 15 through 35.
  Screen on a single still 440 ms before or after the target for an
  exposed bill, preferentially in side view. The still can show another
  call. Mark a rough bill location for display only. Exclude obvious
  duplicate scenes during this screen. Selection on a flank can favor
  stable profiles or certain call spacings.
* Blind visual reference. One AI reviewer reads every frame in muted
  strips without scores or timing cues. Record inclusive first and last
  frames of every visible gap lasting at least two samples. Mark no
  opening or unreadable separately. Use the visible portion at the edges.
  Keep all 75 screened clips in the timing denominator, including misses.
  Lock the labels before inspecting results.
* Automatic prediction. Apply the frozen 0133 profile tracker to the
  whole silent crop. No manual head point or audio enters it. Gape score
  at least 0.15 means open. Bridge one-frame holes and require two frames.
  This threshold is a new choice frozen before evaluation.
* A timing hit requires an opening and closing each within 120 ms of
  detected audio onset and offset for the same interval. Use the outer
  bin edges (±20 ms). If several openings occur, any one may match.
  Test both the visual reference and the automatic predictions against
  99,999 draws of independent uniform replacement midpoints among the
  original 21 positions, retaining each duration and all visual intervals.
  Use one-sided p < .025 per test. Also require at least half the screened
  clips to match to call automatic timing useful. This is a conditional
  timing benchmark, not a causal test. The audio detector can be wrong.
* Separately assess automatic agreement with the visual reference over
  readable strips. Report frame precision, recall and F1 and one-to-one
  event matches using the same boundary tolerance. Compare the real
  audio alignment with ±320 ms shifts. Report errors for the closest
  visual interval when present. No retuning after scoring.
