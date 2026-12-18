# 0535 · Does the posture change between turns?

The 0534 rule compares an early available call with
the next available call from someone else. It can
match across very long gaps. There were few rapid
pairs left, and the signal seemed much weaker there.
Use a new pairing rule for the same recordings.

* Nearest **disjoint** pairs of clean main calls from
  different birds within recording. Within the bins
  0–.3, .3–1, 1–3, 3–10 and ≥10 seconds of onset
  separation, minimize time gap greedily, using any
  event at most once in each bin. Use the signed
  change in mean beak to tail-base distance in the two
  birds. Weight each pair equally, report all cohorts,
  all dates and results limiting to both birds' median
  tag positions changing by at most 50 mm between calls.
  A call-timed marker should work even on the rapid
  pairs. Require ≥55% in the pooled first second within
  50 mm in each of A and B. Show the exact pooled match
  (repeat with a single 0–1 s bin).
* Repeat the first second with a 20 mm limit, explicit
  50 mm/s limits on median body movement speed within
  each call, a cleanly alternating sequence with nothing
  else marked between, and cases with neither bird
  vocalizing except these two marks in the surrounding
  second. Compare first-frame and last-frame assignment
  to tell posture from an isolated motion. Check head to
  tag and tag to tail base, and accounting for apparent
  body size via dividing beak-to-base distance by the sum
  of the three intervening link lengths. These controls
  are descriptive.
* This can establish association with the switch between
  two marked callers, not that a listener can perceive it
  or that it caused the call.
