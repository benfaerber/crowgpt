# 0400 · The reply direction survives a recount

The independent tally matches [0397](../0397-which-side-listens/)
for **all 45 passive and 14 later live sessions**. In all 15
natural-sequence replays it again chooses the right listener.
A much simpler count gets 14/15. The stronger result is the
pattern of one- and two-way replies across controls.

[Plan](PLAN.md) · [Scores](results.json) · [Pace measure](../0396-live-and-replayed/)

## Check the anonymous clocks

Read the original tables again using a binary prefix reader.
Retain only starts, two stream identifiers, day and gap flags.
Sort the stream labels by session-specific hashes. Apply a
separate implementation with arrays of query times and
predecessor/successor searches. No precomputed latency enters.
Only then use the side key and compare with the earlier answers.
In the natural-sequence sessions seven had the living side first in
this order, eight second. Counts and both excess estimates agreed
within 1e−10 with the original code. Both approaches rely on the
study's detections and side assignments.

| Choose larger quantity | Recorded sequence /15 | Fixed /14 | Random /16 |
|---|---:|---:|---:|
| Calls | 7 | 7 | 6 |
| Replies, no silence requirement | 14 | 13 | 15 |
| Same replies per source call | 11 | 13 | 13 |
| After quiet, raw probability | 12 | 10 | 12 |
| After quiet, above baseline | **15** | **13** | **15** |
| Above baseline, restricted study clock | 15 | 14 | 15 |
| Above baseline with clocks reversed | 1 | 0 | 2 |

All reply measures use the first start on the other side 100–800
ms later. A single response can follow several source onsets in
the simple count. The baseline method won 43 of 45 and the count
42 of 45, with repeated subjects. Either rule looks useful here.
It would be premature to prefer the more complex one based on one
extra win. The baseline rule's two losses had margins under 0.25
percentage points. Reversal uses original starts in reverse order,
without synthesizing reversed sound.

## Controls for mutual replies

The release includes 14 combinations of channels from different
live pairs. We checked that every pair of IDs agrees with the
left side of one recording and the right of the other. The 215,016
calls produce mean directional excess **−0.20 percentage points**
(range −0.86 to +0.62 across 28 directions). Neither side is
expected to be responding to this particular other stream.
Both excesses were above zero in **0/14** cases, compared with
**40/40** actual live pairs. The zero cut is descriptive and was
examined after seeing the live data. At the earlier five-point cut,
the counts were 0/14 and 20/40.

Forty wholly simulated pairs give another check. All had both
excesses positive. Fifteen had both above five points. A model
can generate this effect without either side being a live animal.
The symmetric rhythm score from 0396 was also above its shift mean
for 40/40 simulated pairs (mean excess 88 ms), versus 4/10 eligible
swapped pairs (mean excess 1 ms, 999 shifts here). These are controls
on the same study, not another independent population.

## Reused inputs

Fifteen natural playbacks involve **11 living recipients, 13 original
voice sequences and eight original pair sessions**. Two recipients
had participated in the corresponding original. For each original
session compare its weaker directional excess to the mean of
replays taken from it. In all eight the live value was higher.
The mean difference was +10.17 points (one-sided sign flips
p = .0039). Several original sessions share birds, so the nominal
probability is not a population-level test. The mapping comes from
the accompanying key. [0401](../0401-replay-clocks/) checks it
against the actual timing.

Run `run.py` after 0396 and 0397 with the same Python environment.
The binary reader and independent recount run again on every call.
The reversal, clock and negative-control diagnostics reuse the
original implementation and fixed reply settings.

**What changed.** Keep a plain count of possible replies as a
baseline. The two directional excesses distinguish a one-way
influence from shared pace here. They do not by themselves identify
communication, still less the content of a call.
