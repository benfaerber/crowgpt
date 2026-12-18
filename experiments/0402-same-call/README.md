# 0402 · Did a different bird answer the same call?

A new zebra finch answered **19.2%** of originally answered calls
and **16.3%** of originally unanswered ones after matching on
recording and local time. The +2.86 percentage point difference
passes the original source-level criterion. Its size depends on
the comparison window and on nearly simultaneous replies.
Treat this as a small lead.

[Plan](PLAN.md) · [Scores](results.json) · [Matched clocks](../0401-replay-clocks/)
· [Sensitivity to coincident responses](censor.json)

## Two audiences for a recorded sound

Of 15 natural-sequence playbacks, two had the original partner
as listener. Keep the other 13, drawn from seven original sessions
and involving nine new recipients. The matches are on the initiator
alone. Both encounters need at least 2 s of quiet before the start
and coverage through 0.8 s after. The other bird's first start
100–800 ms later counts as a reply. There were 19,540 such
opportunities, 5,882 replies in the original, 2,488 on replay
and 807 replies in both. Raw rates are 13.7% versus 12.3%.

Require at least one originally answered and one originally
unanswered call within each ten-minute block on a given day. This
retains 17,737 opportunities in 826 blocks. Weight blocks within
a replay by n1 × n0 / (n1 + n0), then average replays within
each original session and give each session equal weight. Sparse
sessions with high response rates therefore contribute more
than in the raw estimate.

| Unit receiving equal weight | Difference, points | Positive | Sign-flip p |
|---|---:|---:|---:|
| Original session | +2.86 | 6/7 | .0156 |
| New listener | +3.32 | 6/9 | .0586 |
| Neither original session nor new listener reused | +4.28 | 5/7 | .0313 |

The last row uses a maximum set chosen by session numbers alone.
Some of the same animals still appear in different roles. Two
playbacks to the original partner give +5.86 points, almost all
coming from one of the two. This cannot adjudicate recognition.

## What could make the difference?

- **The next call.** With no further start by the initiator until
  0.8 s in both presentations, the difference is +3.39 points.
  This restriction can select on what the original bird heard.
- **Time and stimulus matching.** With two-minute blocks it is
  +1.46 (p = .070) and with 30 minutes +3.67. Holding original
  duration in 50 ms bins gives +2.26. Restricting the clocks
  to matches within 20 ms leaves +1.97 (p = .063).
- **Correlated detection.** Among all projected recipient onsets
  there were 1,260 nearest matches within 20 ms, 1,208 at 20–40
  and 1,200 at 40–60. Median absolute duration differences were
  40 ms within 20 ms of one another versus 38 ms at 100–300.
  No sharp isolated peak stands out. These are imperfect checks
  for leakage or the same event being detected twice.

Counting any replay reply within 100 ms of a projected original
recipient start as a miss reverses the difference to −5.28 points.
This test is asymmetric. Of 380 replies removed, 379 came from
the originally answered group, the only group guaranteed to have
a nearby original reply.

In a [post-score check](censor.py) give the comparison group a
similar exclusion window, using each answered stimulus's original
response latency in its block as a possible time. Compare lags
from the matched starts themselves. With a ±20 ms window the
advantage is +2.10 points, with ±50 ms +2.18 and with ±100 ms
+1.05 (p = .125). This stress test can exclude genuine consistent
response timing. Neither exclusion settles why replies coincide.

Run `run.py` and then `censor.py` after 0401, in the 0396 Python
environment. The programs reconstruct the opportunities from
both complete clocks. Between them the original and playback
stimuli share a recorded sequence. Even a reliable association
would admit an effect of the sequence or of the detector.

**What changed.** Study whether the original call's own features
predict the reply of a different bird. Do not label a sound as
requesting an answer based on the original response alone.
