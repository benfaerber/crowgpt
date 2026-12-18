# 0415 · Recognize a listener by the timing of its replies?

The magnitude of the playback effect varies across birds in
0414. Does the **shape** of a timing distribution in an older
live conversation help identify a listener in a new setting?
This is a new use of sessions already studied for other questions.
We inspected the design dates and membership before this plan.

## Reference and test

* Enroll all 21 female zebra finches. Keep only the first 26
  live sessions, which collectively include all 21 and predate
  the other 14 live and 64 playback sessions. Thus none of the
  eight original sources of natural replays enters a reference.
  In the 45 passive playbacks take the known listener channel.
  The job is to name the bird among 21, not which side is live.
  Never use partner identity or experimental condition to rank.
* Use only the pair of onset streams with the 0396 breaks. After
  two seconds of joint quiet require a unique opener and a
  further 800 ms of coverage in the segment. Count the listener's
  first following start at 100–800 ms, even if the opener repeats.
  Histogram those lags in 14 bins of 50 ms, including the upper
  endpoint in the last bin. Pool counts within reference bird,
  smooth with weights (1,2,1) and reflected edges and normalize
  to a probability distribution. Use Euclidean distance between
  square roots of the probabilities. Score every recording
  separately, splitting ties. No answers gives a tie for last
  among candidates or no information for a query.
* Primary score is the fraction of alternatives beaten by the
  true bird (half for ties) against all 20 alternatives. Average
  recordings per listener, then listeners equally. Require ≥65%,
  at least ten distinct queries by identity, and one-sided
  p ≤ .05 in 99,999 joint reassignments among the **represented**
  query identities, preserving repeat sessions. Report top one,
  top three and precision of rank. Test whether it also exceeds
  50% against represented alternatives alone. These outcomes
  are related across listeners and trials.

## Boundaries and comparisons

Report each type separately, then the 19 responsive artificial
sessions and the 28 channels of the 14 subsequent live pairs as
secondary tests. Compare median reply time, raw reply fraction,
call rate per observed hour, the bird's own consecutive intervals
in the same range, and the reverse direction (histogram of the
other side following the query bird). Also drop the shortest
150 or 250 ms by starting bins at those delays and show 25 and
100 ms resolutions. Compare to using all openers without the
silence restriction. Keep the primary score unchanged.
Hearing different partners, age, enrollment frequency, side
assignment errors and microphone or enclosure conditions could
all affect these comparisons. No claim about what birds perceive.
