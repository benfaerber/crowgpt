# 0256 · Sequences with known callers

**The timing table is usable after resolving the caller key.** Across
417 files there are 13,308 call annotations, 192 dates and 33 identified
birds. Of these, 29 were recorded as carrion crows, two as hooded and
two as hybrids. Their vocalizations were manually marked in captivity.
The recordings are opportunistic and some callers were inaudible,
unidentified or omitted when sounds overlapped.

[Plan](PLAN.md) · [Results and source checksums](results.json) ·
[Single-bird analysis](../0257-first-and-last-notes/README.md)

## Why the key matters

With file and sequence number alone, 892 of 3,737 groups contain
multiple callers. Include the individual and 4,907 out of 4,908
groups agree with their declared length. We verify the duration
identity on integer microseconds and sort each group by onset.
One exact start/end pair repeats across the input. Eight file names
occur on multiple dates and 55 are used for multiple group labels.

Exclude sequences with incomplete marks (213), a comment or
correction (46), a duration outside 60–2,000 ms (23), inconsistent
metadata (8), overlapping calls of the same subject (3), a pause
over 1 s (1), or a count mismatch (1). Exclusions can overlap.
The clean set includes 12,775 calls in 4,654 sequences, 3,586 with
multiple calls and 2,269 with at least three. The single-bird
analysis uses these sequence-level checks. It also checks sensitivity
to excluding entire files.

## Who else was there?

245 files have two or more callers. Strict comparisons require a
common date, population, group and group size throughout the file,
at least two callers, no more callers than group members and no
questionable sequences. This leaves 4,668 calls in 1,621 sequences
from 127 files, 87 dates and 27 birds. Allowing clean sequences from
partly flagged files yields 179 files. The strict smaller population
has 14 files and the larger has 113. These counts alone cannot
verify that observers recorded every bird on a common clock.

Run `run.py` with the two local CSVs in `data/experiments/0256-independent-sequences`.
No sound detection or inference of identity enters this table.
The IDs used in code are local indices. All outputs are aggregates.

**What changed.** Use the complete single-subject sequences for
timing. Keep the larger population out of cross-caller exploration.
Do not interpret missing marks as evidence of silence, social
avoidance or absence of overlap.
