# 0524 · A second marked caller in 2,049 single-caller clips

**6.09%** of the 33,625 main events share at least 20 ms
with a different bird's vocal mark before adding any
padding. Every named caller and 15 of 16 dates are
represented. In 653 of the 2,049 cases a single second
mark covers at least half the main mark. A collision
might leave the named focal caller perfectly valid.

[Plan](PLAN.md) · [Counts](results.json) · [Local exclusion list generator](mask.py)

### Why checking IDs alone misses it

The two tables contain 33,625 and 3,784 disjoint focal IDs.
There are **zero** raw intersections between two birds
among the main rows alone. But a row in the second table
can include somebody else's call from the first one.

Use the full recording stem, bird and exact start and
end seconds of every mark. Add accompanying calls listed
with each overlap, deduplicating by the same tuple. There
are 37,683 distinct marks compared to 37,409 focal IDs.
Separately reconstruct IDs using group, recording, floor
of midpoint in video frames and bird. This matches all
37,409 focal IDs. For 4,575 accompanying references the
two ways of linking agree every time. They resolve to
3,645 main entries, 578 other-table entries and 352
without a corresponding focal row, including repeats.
There is no need to estimate a common offset from
recording seconds to video frames.

For every mark find the longest intersection with any
single different bird's mark in the same recording. Use
the supplied seconds without rounding. Do not add the
10 ms audio margins. The primary 20 ms test gives 2,576
direct references from the second table into the first,
resolving to the same **2,049 distinct main events** as
the independent interval scan. Of those references,
2,525 point to a longer main call.

| Shared time | Main | Overlap table |
|---|---:|---:|
| Any positive | 2,307 | 3,285 |
| ≥1 ms | 2,305 | 3,279 |
| ≥20 ms | 2,049 | 2,911 |
| ≥50 ms | 1,513 | 2,091 |
| ≥100 ms | 486 | 594 |

Rounding the duration to milliseconds first gives 2,056
main events at 20 ms. Small differences at a boundary
are expected. The largest shared fraction among the
2,049 has a median of 39.3% across main calls. The
cohort counts are 1,087/16,219, 946/11,577 and 16/5,829.
Among birds in the middle cohort, one has 668/4,589
and another 173/4,923. The table designated for overlap
also contains 154 rows that list only one bird color.
Nearby marks by a single bird, or marks sharing only
padding, do not establish simultaneous vocalization.

### Video check

Use the timestamped version of the main data to restore
original start and stop times by exact ID. The unpadded
and context versions agree on experiment, recording,
date, name, index and color. All 33,625 stored 3D pose
arrays are identical, after removing one additional frame
at either end of 32,996 context versions. The other
629 already have the same length.

For the 2,576 cross-table references, align their two
tight pose arrays by the supplied video clock with one
frame of padding. **2,529** have every coordinate identical
in the shared frames. Moving one array by one frame in
either direction gives zero exact matches. The other
47 share 33–97% of coordinates exactly (median 83%).
This verifies shared recording time. It cannot determine
whether a microphone could resolve both voices.

### Reuse

Run `python run.py` with NumPy, SciPy, soundfile, pyarrow
and three local tables under the input root in
[collisions.py](collisions.py). The local source notes
specify revisions, projected columns, schema and digests.
Run `python mask.py` to create the matching experiment's
private `main.csv`. It includes every main ID, the longest
signed overlap in ms, flags for any intersection and
≥20 ms, and a stricter flag for a different bird being
more than 10 ms clear. A blank gap means no other marked
bird in that recording. 31,158 events pass the strict
rule. The screen cannot catch an unmarked second bird.

**What changed.** Keep the original labels. When a test
requires one audible source, exclude nominal collisions
and show performance on both sets. Keep recordings intact
across splits when training on either table.
