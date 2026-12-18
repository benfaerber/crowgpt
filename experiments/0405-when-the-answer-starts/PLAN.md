# 0405 · Do longer calls shift the answer window?

0403 found a small tendency for longer calls to have a reply,
conditional on 250 ms without a new start. A response clock tied
to the end of the sound could create such a difference. This
follow-up reuses recordings. No independent replication is implied.

## A wider view of the same calls

Use the 0403 sessions with the same subject exclusions in each
fold. Keep the two-second prior quiet, previous-end guard of 50 ms,
full segment coverage to 1.2 s and 50–200 ms stimuli. In the 13
natural-sequence replays take duration from the original recording
as before. Require 250 ms without another **original** onset to
protect the duration measurement. For both types of presentation
require no second playback onset through 250 ms. Count the new
listener's first start, even if early. Treat exact ties as ambiguous.

1. Compare answered with unanswered sounds by duration in the
   ten-minute blocks of 0403. Primary window **100–800 ms** after
   the start with no condition on an early reply. Report the same
   comparison for 100–1,200 ms, 100–249 ms, 250–800 ms with and
   without the 250 ms guard, 50–600 ms after the end, and for
   stimuli with no further playback onset for 800 ms. Report
   random and fixed playback pooled by listener as a check.
2. Given a reply **50 ms or more after the stimulus ends and by
   800 ms from the start**, which clock better predicts its time?
   Fit a smooth discrete log density on 10 ms ticks with a knot
   every 50 ms and a second-difference penalty as in 0367. For
   every stimulus duration, normalize over the *same permitted
   reply times* for all clocks. A clock starts at a fraction
   0, .25, .5, .75 or 1 of the duration. The primary comparison
   is 1 vs 0 in bits per reply. Check 250–800 ms from the start,
   a 100 ms end guard and an end guard of 50 ms through 1.2 s.
   Check no subsequent playback start for 800 ms. Repeat using the
   playback recording's measured duration for the test stimulus,
   which risks coupling to reply detection.
   
Train clocks on 30 fixed and random-interval sessions, omitting
the test trio as live subjects. Also check prediction on left-out
living subjects within these 30 sessions. Compare the full start
and finish rules on simulated onset-timed and end-timed replies
and a uniform control with identical selection.

For each of the two primary questions seek positive mean gain on
natural-sequence replays (at least 2 accuracy points or .01 bits),
at least six original sessions, a majority positive and one-sided
sign-flip p ≤ .025 across source sessions, with a positive average
by new recipient. Give replays within source and sources equal
weight. A smaller threshold, fractional clock or alternative
window is descriptive only. A clock win could reflect detector
effects, common acoustic features, variable reply rates, time
warps or later playback calls. Even a clear duration effect
cannot demonstrate that extending the same stimulus would cause
more or later answers.
