# 0258 · Which way does the fast exchange go?

**In one pair all 12 switches within 300 ms were in one direction.**
This is a discovery observation. One partner had 12 of 35 switches
that fast and the other zero of 30. These observations span five
dates. All four exactly abutting annotation boundaries are in that
pair. The contrast also exists with those four set aside.

[Plan](PLAN.md) · [Results](results.json) ·
[New population test](../0259-validate-turns/PLAN.md)

Only 32 clean switches survived the strict whole-file rule from
0256. Two were within a second. Keeping files with some flagged
sequences, while retaining those sequences as barriers to adjacency,
gives 100 switches in 23 files. We require a common group and
date, two clean consecutive sequences in the complete annotation
order and no overlap with neighboring sequences. Twenty gaps
were at most 1 s, including 17 from that one pair. The gaps can
span unmarked events. Calling rates, annotation rules, roles and
the types of calls made by each bird could all affect this pattern.

The sparse sample gives little scope to match pace and sequence
length within a bird in the same file. Comparing switches with
same-caller repeats would make short transitions look special by
definition. Instead, compare the two directions of a switch within
a pair. This narrows the question to whether one bird tends to
come in faster and whether the direction recurs on other days.

Run `run.py` after 0256. The larger set was checked for counts of
pairs with recording opportunities on multiple days. No relative
timing or order from those birds entered this exploration.

**What changed.** Lock one directional timing comparison for 0259.
One pair cannot establish a general rule about answering calls.
