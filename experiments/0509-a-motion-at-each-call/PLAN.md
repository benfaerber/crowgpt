# 0509 · A movement at each call?

We have one hour of synchronized movement and sound in
0508 and 100 likely adult crow call annotations. They
form ten groups at an onset separation of 20 seconds and
six at one minute. There is no individual caller field.
A repeatable movement could arise during vocal production,
response, shared activity or movement noise selected by
the annotator.

* Without using sound for features, test whether a common
  **directional movement** is present at annotated onsets.
  Use the 0508 join (+27 accelerometer samples). Cut
  windows from 300 ms before through 500 ms after each
  onset. Subtract each axis's window mean, then divide
  by the joint Euclidean norm of the three accelerometer
  trajectories. Average these vectors by group. Center
  each group relative to its mean over the same calls
  shifted together by −4 to +4 seconds in .1 s steps
  including zero. Keep the scale, so poorly aligned calls
  give a weak template.
* Average pairwise dot products between groups at the
  true times. Compare to 99,999 draws shifting every
  group independently and recomputing the entire score.
  Also rank the correct offset of each group against the
  80 alternatives using the centroid of all *other*
  groups. Require a positive score with upper tail ≤.05,
  mean pair rank ≥65% and eight of ten ranks above half.
  The shift comparison requires approximate stationarity
  under the null. It is a diagnostic on one recording.
* Check onset timing ±40 ms, call end instead of start,
  pre-onset (−.40 to −.06 s), post-onset (+.06 to +.40)
  alone, individual axes and grouping at 60 s. Show
  trends in absolute motion too. As a different test use
  the centered norm of dynamic acceleration over the
  primary time window. Include direction-blind, velocity
  and amplitude measurements only as secondary evidence.
  Compare unknown-labeled events and call groups, inspect
  single-event ranks and repeat the group score omitting
  each group in turn. Check association with loudness
  separately. No implications for a listener if the
  marked calls came from the tagged bird itself.
