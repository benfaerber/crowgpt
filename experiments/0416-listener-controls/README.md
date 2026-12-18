# 0416 · Two listeners to the same sequence

**The older reply profiles correctly assigned both birds in
13 of 13 live-to-replay comparisons.** In each comparison two
candidate names were supplied. A different bird had heard the
recorded sequence of a live caller. This is an easier problem
than picking a name from 21. In that task only 9/45 passive
playbacks were first choices.

[Plan](PLAN.md) · [Matched tests](results.json) · [Channel and parser checks](audit.json)
· [21 candidates](../0415-which-bird-is-listening/)

## Hold the caller fixed

Keep [aligned calls](../0401-replay-clocks/) with two seconds of
joint quiet before them in both recordings. For each listener,
form a histogram of the delay to the first start at 100–800 ms,
as in 0415. Match the two profiles to two earlier references,
one for each bird, choosing the assignment with the smaller
sum of distances. Neither query recording entered enrollment.
The identity of the live source and which bird was tested in
which role are used for evaluation only.

| Shared openings | Openings across comparisons | Live replies | Replay replies | Correct assignments |
|---|---:|---:|---:|---:|
| All eligible | 19,540 | 5,882 | 2,488 | 13/13 |
| Answered in both | 807 | 807 | 807 | 12/13 |
| Aligned to 20 ms | 17,468 | 5,361 | 2,211 | 13/13 |
| Drop possible original replies within 100 ms | 19,160 | 5,503 | 2,108 | 13/13 |

The second row fixes the number of replies and exactly which
openings they follow. One success there was by just 0.00009
in total distance. Two other comparisons involved two playback
listeners to the same sequence. Both assignments were correct
even with only the 153 jointly answered stimuli, 148 of them
in one comparison. Some openings were used in more than one
comparison. The two replays to the same listener as in the
original cannot test a two-name assignment.

The profile check was specified after seeing the 0415 ranks.
Recordings, roles and names recur, and the most similar
sequence matches need not represent all playbacks. Counting
these as independent coin flips would overstate the evidence.
The original listener could also shape the sequence to which
the second listener was exposed.

## Is a good rank just the rate, side or amount of data?

Percentage of alternatives beaten, averaging within bird first.
All passive tests use the same 45 recordings unless restricted
by the available reference side.

| Comparison | Birds | Recordings | Rivals beaten |
|---|---:|---:|---:|
| Original rank | 15 | 45 | 70.6% |
| Five closest reference call rates | 15 | 45 | 75.3% |
| Five closest response fractions | 15 | 45 | 67.2% |
| Five closest answer counts | 15 | 45 | 70.1% |
| References on left only | 11 | 28 | 71.0% |
| References on right only | 13 | 37 | 66.6% |
| Equal replies, up to 100 | 15 | 45 | 65.2% |
| Equal replies, up to 25 | 15 | 45 | 58.0% |

The five-rival comparisons use the true bird's enrollment values
to define rivals. They test confounding, not an available shortcut
at prediction time. Playback birds are coded as right. The side
tests omit enrollment session 7 due to inconsistent keys and
require the same side for all candidates in a comparison. This
leaves 15 left and 17 right candidates. Labels cannot exclude all
effects of enclosure or recording conditions. For equal size, draw
without replacement in the query and every reference separately
300 times, down to the shortest available profile for that trial
if needed. The 100 cap was reached in 41 trials, the 25 cap in 44.

## Can unrelated streams do the same thing?

All 14 later live pairs are new pairings relative to enrollment.
The 28 real channels give 78.1% against alternatives. The same
birds in mismatched combinations give 54.0% (joint name shuffle
p = .101). A second parser with a different channel order and
another calculation of reply times reproduced every one of
101,538 delays across the 144 enrollment and test channels.

Run `name_audit.py` then `run.py` in the 0415 environment, with
the 0401 alignment indices. Tests cover assignments and their
reversal, ties, no answers, exact histogram recovery and equal-size
sampling. These are sensitivity tests on existing sessions.

**What changed.** Carry the two-listener comparison forward,
especially the jointly answered openings. Require identity-level
controls and distinguish a whole profile from a single response.
