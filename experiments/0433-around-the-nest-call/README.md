# 0433 · The partners in the nest-call recordings

**A short episode accounts for nearly half the close mate
combinations in the smaller rook colony.** Most of that exchange
is missing from the selection of clear nest calls used to study
individual voices. The distinction matters if we want to study
interaction using a library of individual sounds.

[Plan](PLAN.md) · [All tests and per-bird counts](results.json) ·
[Crosswalk](../0432-winter-to-the-nest/audit.json)

## Removing calls from the partner comparison

Repeat [0340](../0340-social-timing/README.md). Rank a mate
against other birds of the mate's sex by the number of starts
within one second in either direction, divided by the geometric
mean of their total numbers of calls. Count ties as half. Also
ask how often any mate comes first against everyone.

| Retained calls | A rank | B rank | Close mate combinations, A / B | Mate first, A / B |
|---|---:|---:|---:|---:|
| All 10,621 | 96.5% | 100% | 398 / 49 | 10 of 12 / 3 of 4 |
| Exclude 356 selected nest calls | 95.8% | 100% | 386 / 44 | 10 / 3 |
| Also exclude nest notes | 96.5% | 50% | 385 / 23 | 10 / 1 |
| Exclude just nest notes | 96.5% | 50% | 397 / 23 | 10 / 1 |

Nest notes here mean the strings `bouin` or `nest_call` in the
original observer's event or comment, ignoring case. Neither is
an independently verified behavior. In B just one recording
has these notes. **One pair of females produced 23 of the
49 close mate combinations** in that recording, with the earlier
starts spread over 127.32 s. A nest note was present for 22
of those 23 and a chosen nest call for only two. A second pair
accounted for another four in just over two seconds. This is a
follow-up after seeing the unstable result in B.

## Does a partner enter right after one of the selected calls?

**The primary test failed.** Use the seven shared recordings.
Match by time and exclude six cases where the identity differs
between studies. A partner enters if the very next annotation
is its named non-song call, beginning 0–500 ms after the focal
call ends. Compare other non-song calls from the same female
in the same file, excluding the nest notes, selected calls
and the string `beg` in the notes. Controls could still include
unmarked nest calls.

| Counted event | Selected nest calls | Comparison calls | Difference |
|---|---:|---:|---:|
| Partner immediately after | 3.48% | 3.55% | −0.07 points |
| Partner immediately before | 1.60% | 6.35% | −4.75 |
| Same bird immediately after | 22.28% | 32.08% | −9.79 |
| Other bird outside the unit immediately after | 0.60% | 2.25% | −1.66 |
| Any partner entry in two seconds | 10.91% | 10.43% | +0.48 |
| Immediate partner, matching prior partner activity | 3.69% | 5.27% | −1.58 |
| Immediate partner, after five seconds of own quiet | 4.95% | 5.10% | −0.15 |

There were 10 entries in 350 selected calls and 22 in 1,388
comparison calls. The table gives equal weight to the eight
females. Within each, weight files by the product of both class
counts divided by their sum. The main test had four positive
differences and p = .523 for an increase over 256 whole-female
sign assignments. Files and partners can be shared between
females. In the last two rows re-form the matching groups using
the preceding ten seconds of partner activity or restricting
to starts after a five-second pause.

## The result depends on the selection

Expanding cases to include the other nest notes in the seven
files gave 9.80% vs 3.89% (p = .031), or 10.30% vs 5.02%
matching prior partner activity (p = .016). Both are secondary
and unadjusted. The largest individual difference came from
one female in B, with 8 entries after 18 cases vs one after
seven comparisons. In A alone the expanded comparison was
3.85% vs 2.12%. A short event with repeated switches can
dominate such differences. The selection for a voice study
can favor clear, isolated calls. The broader notes can
oversample an obvious interaction. Neither comparison can
establish that the nest call solicits an answer.

Run `python run.py` after making the two annotation tables
available as in 0432. No audio is needed for this calculation.

## What changed

Keep A and B separate. Do not use the selection of clear
nest calls as a complete timeline. Test whether the two
caller identities in B's short exchange can be corroborated
by acoustics on separate dates.
