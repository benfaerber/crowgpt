# 0396 · How much shared pace can be produced by a recording?

A four-bird-pair flock passed the timing test in 0394. A smaller
sample of manually marked couples did not (0395). Now test it in
multi-day sessions with two females. Then break the feedback loop.
A living bird can adapt to a recorded sequence, but the recorded
sequence cannot adapt to that bird.

This plan follows inspection of the experimental design and label
processing procedure, before scoring any event times. The design
lists 40 live sessions (21 distinct ID strings), 15 yoked playbacks
(11 IDs), and controls with fixed and random intervals, a responsive
model and a timing-responsive model with randomized call choice.
Check identifiers against the event tables and side keys. Do not
resolve conflicts using timing results. Preserve discrepancies in
the audit. No model training or live intervention.

## Test already specified in 0394

Use the same signed change score, **0.2 to 4 s** between consecutive
onsets of one side and **at most 0.5 s** between anchors, endpoints
inclusive, in integer microseconds. Use every two-sided comparison.
Keep calls assigned to either of the two sides, regardless of type,
within a session day. Do not bridge missing days. Remove exact
duplicates on the same side and mark emission or mapping anomalies.
Count the fraction of starts less than 50 ms apart across sides.

Hold fixed the first and last starts of every eligible run on
each side. Circularly shift its gaps independently and rescore,
including reselecting all pairs of anchors, for 1,999 draws. Average
all comparisons in one session. Report equal-session means, counts
and distributions, per-condition pooled results, and estimates
after removing anchor pairs <100 ms apart. Use zero gain where a
draw has no comparisons. Use sessions with ≥25 real comparisons
for the main summaries, report the coverage and also repeat with
all sessions including zeros. A mechanism with no eligible runs
is uninformative about matching.

1. **Live transfer.** Require a mean gain of at least 10 ms, greater
   than the rotation null (one-sided p ≤ .05) and above its rotation
   mean in a strict majority of sessions. Check the sign and mean
   of excess gain in a maximum set of bird-disjoint sessions chosen
   by the session numbers alone. Report leave-one-bird-out ranges.
2. **Does live exceed yoked?** Subtract the rotation mean per
   session, then compare live and yoked means for the same female.
   Use all qualifying sessions containing her with equal weights.
   Require at least six matched birds, a mean difference ≥10 ms in
   favor of live, a majority in that direction, and p ≤ .05 across
   all sign flips of the paired contrasts. Test only upon passing
   step 1. Report raw scores including the yoked-only rotation test,
   all paired differences, bird omissions and an alternative with a
   single live session per focal bird and no reused live partners.
   These labels were not necessarily randomized. Reused birds and
   stimuli make sign flips illustrative. Even a precise difference
   could reflect recording, rate or schedule differences.

## Other controls

Display the remaining conditions descriptively. The fixed schedule
at 5 seconds or more should rarely be eligible. Many short runs on
that side would be a warning about diarization. Show onset counts,
durations, overlap and qualifying fractions across conditions.
Report both model conditions regardless of direction. Timing
adaptation alone may produce matching changes. No statistic in
this experiment identifies who led, what a call meant or whether a
bird treated an artificial partner like a living one.

### Recording gaps

The methods report stereo misalignment and missing segments for
live sessions 1–26. Following a methods check before receiving
the event tables, split runs on the provided next-call missing-data
flag as well as at day boundaries. Also repeat the transfer and
live/yoked contrasts using only the later continuously recorded
14 live sessions and all playbacks.
