# 0529 · Watching a quiet movie

Can a caller be identified from visible movement alone
in the three groups of 0524? No microphones, no tag
signal or color, no names, day, history, or candidate
index in the predictors. The supplied tracks depend on
identity tracking, and the window comes from sound.

* All 33,625 main events. Each is a multiple choice among
  the birds in its pose array, including the bird in the
  third cohort with no labeled calls. Use true caller
  only in training rows and assessment. Compare a simple
  untrained score (median speed of beak relative to the
  head) and a tree classifier of relative motion. Fit
  only on the other two cohorts. No hyperparameter
  selection on held-out data. Target a gain of ≥10
  percentage points over uniform choice in each cohort
  for the learned score, and beat uniform for at least
  eight of ten callers. Report both methods, each day,
  cohort and bird. This is a new cross-cohort analysis
  with all other-cohort data available as training,
  separate from official split rankings.
* Motion features include within-bird distances, speed,
  curvature, posture and changes in landmark vectors
  across frames, and within-event ranks. Include no
  absolute location. Compare static shape, motion
  restricted to relative changes, and speed of the head
  and tail. Check ≥20 ms collisions and the subset with
  10 ms of clearance separately. As negative controls
  permute the mapping of candidates in test examples,
  and rotate event labels within the same recording
  to expose an identity or recording shortcut. Also
  inspect a severe same-recording comparison pairing
  events from different callers so that always choosing
  the same individual cannot solve it.
