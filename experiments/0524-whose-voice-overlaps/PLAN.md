# 0524 · Whose voice overlaps?

Audit the timing links in three group experiments before
testing overlap detection. The two label tables have
33,625 and 3,784 different focal event IDs with no
intersection. In the first viewed example a focal event
from the smaller table names a concurrent partner whose
frame and pose seem to match the first row of the larger
table. Also, 154 smaller-table entries list just one
distinct caller color. Do not infer a labeling error
from row counts alone.

* Use recording, bird, and the integer floor of the
  mid-frame as a candidate key. Check its uniqueness and
  exactness on the smaller table's focal entries and on
  the timestamped companion table if obtainable. Identify
  which companion vocalizations appear as focal records
  in the main table, smaller table or neither. Count
  multiple candidates. Never match by a global frame
  offset between files.
* Within each source file, perform interval intersections
  in **seconds** before padding. Require distinct birds.
  Count actual shared time separately from close calls,
  shared padding, and adjacent notes by the same bird.
  Report both directions and the number of speakers and
  cohorts involved. Treat shared time of at least 20 ms
  as material in the primary count. Report ≥1 ms and
  ≥50 ms as well. If precise time is unavailable, provide
  bounds from the frame interval and label the uncertainty.
* Verify timing by exact join to companion metadata,
  overlap in independently stored pose trajectories, and
  agreement of shared waveforms wherever available.
  Test whether duplicated data or an off-by-one error
  can create the pattern. Do not change the supplied
  labels. This is an audit of dataset definitions, not a
  claim about whether animals understand one another.
