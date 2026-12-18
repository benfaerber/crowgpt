# 0404 · Which of two calls was a finch answering?

Use only events for which the later bird answered, with the same
training and test split as 0403. In each test comparison the two
stimulus sounds were measured in a **different recording** from
the one containing the two actual replies. Neither stimulus feature
vector can include the new reply. All four measurements are current
calls. No onset or latency enters the assignment. The parent
study already reported acoustic covariation. We test whether its
direction can be learned across experimental conditions and used
for out-of-sample assignments.

Keep the 0403 onset, clearance and coverage conditions. Additionally
require 50 ms between the previous sound's end and the reply onset
and from the reply end to the next onset. No intervening playback
call is permitted. Require the reply to last 50–250 ms.

## Procedure

Rank each acoustic coordinate in [−1,1] separately for initiator
and responder within a session. Compare pairs of exchanges within
a ten-minute block of a day and session, with at least 3 s between
stimuli. For two stimulus vectors and two response vectors, take
the difference of the first two and of the last two, in the same
time order. Their outer product is insensitive to which exchange
comes first. Estimate the association matrix by averaging such
products within a playback session and then across sessions of
one listener, then across listeners, excluding each test group of
three birds as in 0403.

For the natural sequences, a positive inner product of this matrix
and the test outer product picks the true pairing, negative chooses
the swap. Give half to ties, equal weight to comparisons within
session, then sessions within original, then originals. Seek ≥55%
with ≥6 informative original sessions, a majority positive and
one-sided p ≤ .05 by sign flips at source level. Repeat grouped by
new subject and with neither repeated source nor repeated subject.
Compare duration alone, and ask whether shorter comparisons (≤60 s)
show the same tendency. Controls include close lags (within 100 ms
of each other), close stimulus durations (within 20 ms), and the
following eligible reply instead of the actual one, within the same
day. Show all sample counts. This is a second exploratory test.
Correct assignment would still allow a common acoustic property,
overall activity or detection differences as explanations.
