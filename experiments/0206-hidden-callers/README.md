# 0206 · Two independent runs from the same microphone

[Plan](PLAN.md) · [Development](part0.json) · [Reserved contributors](part1.json)

Find two natural acoustic runs from different apparent positions in
each recording. Require at least three calls per run with no other
position active for 500 ms on either side or during the run. Choose
one pair per file and overlay it at six evenly spaced offsets from
a random starting phase. The original automatic starts serve as
references. The two tracks may still contain noise or other birds.
There are 118 files from 59 development contributors and 200 files
from 57 different contributors in the check.

| Method | Recall | Precision | Entire pair correct | Middle half among recovered overlaps |
|---|---:|---:|---:|---:|
| Development, blind | 28.8% | 89.6% | 33/708 | 80.1% |
| Development, isolated examples | 72.5% | 90.8% | 103/708 | 82.4% |
| Check, blind | 19.8% | 93.8% | 66/1,200 | 81.8% |
| Check, isolated examples | 75.2% | 91.7% | 225/1,200 | 80.1% |

The blind detector finds spatial signatures on the mix. Give it
the more favorable assignment of output directions when scoring.
The second method estimates both directions on the original isolated
tracks. Both heavily favor calls placed away from each other. The
true middle fractions were 50.1% and 50.8%. A correct start is within
100 ms on its own source. A perfectly recovered pair has no added or
missing starts. A file can contribute six trials.

Run `run.py 0` and `run.py 1` in this directory with the BirdNET
environment after 0197 and 0201. Half 1 was scored only after the
0207 and 0208 choices were frozen.

**What changed.** A good example of each direction helps. Requiring
one sound to dominate still misses calls during overlap. Measure
energy and source evidence separately.
