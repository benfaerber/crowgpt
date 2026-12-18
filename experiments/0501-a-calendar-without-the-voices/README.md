# 0501 · Remove the voices that carried the reward

**47 of 119 transitions** were still identifiable after
removing every identifiable voice × call type that could
ever pay for that listener. That leaves 13,681 trials and
217 empty cells. The order of two tasks was right 453 of
650 times, 69.7%. Neither the missing cells, trial counts
nor other listeners' behavior gave similar results.

[Plan](PLAN.md) · [Results](results.json) ·
[Decoder](../0477-the-erased-calendar/) ·
[Stimulus audit](../0500-whats-in-a-filename/)

## What remains of the calendar?

The decoder sees one listener's off-diagonal wait rates on
unrewarded types on the final date of each task. It gets
neither dates nor audio. Earlier targets count more the
closer they are to the present. Use [0478's](../0478-what-the-decoder-can-see/)
exact enumeration, random labels, row centering over
available entries, empty entries neutral and lexicographic
tiebreak. The order of the two tasks is scored for every
unordered pair, regardless of adjacency. An independent
uniform order would average 10.9 transitions and 325 pairs.

| Filter or control | Trials | Missing cells | Links | Pairs |
|---|---:|---:|---:|---:|
| Original | 58,565 | 0 | 79 | 523 |
| Remove ever eligible filenames | 53,631 | 23 | 74 | 514 |
| Omit unknown speaker labels | 55,813 | 0 | 78 | 498 |
| **No eligible voice × type** | **13,681** | **217** | **47** | **453** |
| Also omit types eligible under abbreviated names | 9,912 | 457 | 37 | 469 |
| At most one per identified opening per cell¹ | 10,578 | 240 | 40 | 410 |
| Opening absent anywhere eligible | 14,182 | 188 | 45 | 402 |
| All components absent anywhere eligible | 12,154 | 279 | 36 | 411 |
| Availability of primary cells only | — | — | 12 | 345 |
| Counts of primary cells only | — | — | 12 | 309 |
| Other listeners with the same gaps | — | 217 | 12 | 334 |

¹ Starting from the primary restriction. The two acoustic
checks start from named speakers and complete component
lists instead. Exclude any speaker × type if it has a
partially untraceable eligible filename. The original and
filename rows reproduced all 24 previous decoded sequences.
For the availability and count controls even zeros are
supplied. All 12 availability solutions had ties.

**Primary.** Exclude unknown codes and remove a speaker's
entire call type if *any* identified presentation of that
speaker producing that type was eligible for reward to
that listener, including future dates, training days
and discarded trials. This is a retrospective selection.
It doesn't remove other call types produced by that speaker.
Even removing categories with abbreviated eligible labels
leaves a signal. The latter check counts NC as a possible
nest call. All 12 primary solutions are unique, with two
to seven correct links per listener. They clear the target
of 40 links, 65% of pairs and both scores above controls.

Three random draws from the original trials preserving the
same counts per cell gave 58, 47 and 40 links, and 461,
416 and 404 pairs. These are illustrative. The reduction
relative to 79 links can reflect smaller counts and missing
cells. It need not be a measure of voice memorization.

## How much is truly new?

The primary table includes 2,643 DC, 2,607 Te and 613 Th
trials, filling 113, 116 and 106 cells respectively. No
distress trials remain. [0498](../0498-the-first-recording/)
verified the opening convention on examples of the first
three types, without verifying every file or the remaining
positions. All listeners had some earlier, abbreviated
training labels. No condition proves a sound was never
heard.

If we keep only the first presentation of a traceable
speaker × type, 499 trials in 151 cells remain. If we
reject all files with prior identifiable component
overlap, 530 trials in 158 cells remain. Decoding gives
ten and eight links respectively, with ties in every
listener. These are poor tests of the phenomenon. The
filters themselves depend on presentation order.

Run `python run.py` with 0478 and 0500 available.

**What changed.** A history effect can generalize beyond
the particular voice carrying the reward. Preserve the
sparse-table and count checks. The effect on wholly new
material needs a more direct comparison.
