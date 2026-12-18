# 0520 · How often does unanimity hide two voices?

**154 of 196** marked overlaps still produced four votes
for the same bird. Even in continuous recordings the four
microphones agreed on a single winner 15 times in 18
overlaps. Unanimity fails as a check for a lone voice.

[Plan](PLAN.md) · [Counts and length differences](results.json) · [The single-speaker comparison](../0518-heard-across-the-room/README.md)

### A matched choice

In the two 0518 files use the union of a pair of overlapping
segments with different labels. Ignore larger connected
components. Match each to a single in the same file by
closest log length, in chronological order, without reuse.
In the additional 0520 excerpts use 196 hand-confirmed
overlaps and 196 single-segment matches from the same two
birds. Only four matches are in the same file. All singles
come from one day while overlaps span seven. The first
continuous pair recurs in these files. Its continuous
recording was excluded from this selection.

For each segment, retain 100 ms of padding at each end
for filtering. Measure the two tags' best absolute
correlations over ±5 ms at 700–3,200 Hz, averaging the
four wall microphones. Does the weaker mean correlation
rise when both birds vocalize? A hit means the two-voice
segment has the larger value, counting a tie as half.

| Score | Continuous 1 | Continuous 2 | Selected |
|---|---:|---:|---:|
| Weaker correlation | 6/9 | 6/9 | 135/196 |
| Room shifted forward 75 ms | 4/9 | 7/9 | 34/196 |
| Lower body RMS | 8/9 | 8/9 | 196/196 |
| Lower / higher body RMS | 7/9 | 6/9 | 193/196 |

The fixed correlation rule missed 75% in all three groups.
Of the selected comparisons, 186 match length to a sample
and 193 are within 20% (134 hits). The singles include
123 from the first channel (88 hits) and 73 from the other
(47 hits). Only one of four within-file comparisons was
correct. Shifted correlations can favor the unmarked side
where background dominates and a short shift can still
leave part of the original segment.

The lower body RMS tracks the labels remarkably well in
the selected data. Annotators screened for both activity
on the two body channels and clean sound on the room
channels. This makes a high score especially likely. The
difference in recording days also allows changes in gain,
noise or tag placement. In the two continuous files 13/18
length matches are exact, all within 20%. All nine single
controls in the first file and two in the second come
from sensor zero. These are repeated vocal segments.

Run `python two_marks.py` with the availability indices
and local labels, then `python run.py` with the 0518 files,
the software listed there and the 392 checked excerpts
in the local experiment directory.

**What changed.** Test both body levels before ruling out
a second caller. Unanimity between microphones cannot make
that decision.
