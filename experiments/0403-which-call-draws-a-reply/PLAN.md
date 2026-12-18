# 0403 · Can the sound predict an answer on another recording?

0402 found a small tendency for the same original calls to be
answered on replay. Previous work on this corpus already reports
response selectivity and variation in call structure. The question
here is **transfer**. Can an acoustic rule trained in randomly
chosen playbacks order calls in previously recorded natural
sequences by the probability of a later bird answering them?

## Protect the predictor

Learn from the 14 fixed and 16 random-interval sessions, which
used randomly selected calls. Test on the 13 replays from 0402
that have a new listener. For a given replay, exclude from training
all sessions in which its new listener, the original caller or the
original partner was the living subject. We cannot identify every
voice in the playback banks or guarantee novel stimulus identities.

Use only 24 current-call measurements. For the natural-sequence
test, take them from the **original** stimulus recording, never
from the recording containing the reply to be predicted. Use the
0401 onset matches and the 0402 joint quiet of two seconds, with
coverage through 800 ms. Require the measured call to last 50–200
ms and no other onset in the next 250 ms in any relevant recording.
Require 50 ms since the previous sound ends. A reply is the first
new listener onset 250–800 ms after stimulus onset. This is a
conditional question about later replies. A bird can reply earlier,
and some later replies can follow further playback calls.

## Score

Use ranks scaled to [−1,1] within each recording and candidate side
for every acoustic feature, midrank ties and missing values set to
the middle. Scale on the full eligible feature set without seeing
the answer labels. In training form the difference of mean ranks
for answered versus unanswered calls in each ten-minute block,
weighted by n1 × n0 / (n1 + n0). Average within each session, then
over sessions of one living listener, then over listeners. Score
each test stimulus by its dot product with this vector. No fitting
on replays, time-of-day features, response information, call-type
labels, interaction history or identity predictors. Report the most
influential dimensions using the training contrasts alone.

Compare all answered versus unanswered stimuli in the same
ten-minute block of a replay. Award half for ties. Give blocks the
same harmonic weighting as in training, then average replays within
each original source session and finally the sources equally. The
first criterion is ≥58% and one-sided p ≤ .05 from all source
sign flips against 50%, with a majority above half and ≥6 original
sessions represented. If passed, require ≥3 points over simply
choosing the longer sound, and p ≤ .05 for the paired gain, before
favoring the full acoustic rule. Show the result grouped by new
recipient and on disjoint source/recipient pairs. Repeated source
birds and stimuli prevent independent-trial inference.

## Diagnostics

Report the rule with duration removed and one using the single
largest absolute training contrast in each fold. Hold measured
duration close using fixed 20 ms bins in the test comparisons.
Try two-minute blocks. Exclude any new stimulus during the full
800 ms. Look separately at originally unanswered calls. Show a
negative control using the previous eligible stimulus within the
same day in place of the current one, with no circular wrap. Retain
the same relevance limits on original study, birds and type of call.
This will not establish whether one feature causes a reply.
