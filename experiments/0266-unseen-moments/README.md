# 0266 · Additional muted review of bill contact

**Eleven new insertion intervals** from ten clips and ten
uploaders met the visual rule. The footage comes from the existing
video collections. The new marks cover different times in the
same archive. Birds and scenes can repeat.

[Plan](PLAN.md) · [Results](results.json) ·
[Audio check](../0267-sound-across-contact/README.md)

| Prior visual screen | D, clear display | P, possible |
|---|---:|---:|
| Clips with unmarked footage | 26 | 36 |
| Sections | 37 | 51 |
| Seconds screened at 2 frames/s | 723 | 1,598.5 |
| Candidate views | 64 | 117 |
| Detailed frames at 8 frames/s | 1,536 | 2,792 |
| Distinct seconds in detailed review | 177.375 | 326.25 |
| Eligible insertions | 8 | 3 |
| Eligible touches | 10 | 15 |
| Eligible uncertain meetings | 27 | 44 |

The omitted periods lie inside the earlier detailed review or
outside available footage. An earlier thumbnail screen could have
shown some scenes. One AI observer inspected silent grids. No
sound measure selected the times. The coarse screens in `screen.py`
led to `d.tsv` and `p.tsv`. The close views from `detail.py` led
to `observe-d.tsv` and `observe-p.tsv`. Use D and P separately
as command arguments. `observations.py` verifies the view and
annotation hashes. `run.py` merges overlapping views, counts the
marks and checks for replays.

Marks use one-based inclusive frame ranges within each view.
I requires visible insertion into a directed open gape over at
least two frames, with approach and separation. T indicates
possible touch, O uncertain or obscured and N no supported
meeting. F marks a possible object in two insertion views. E
flags a possible edit. Active and inactive ranges describe
visible display status where readable. They do not establish
individual identity or which bird made a sound.

Compare one second at each new insertion against sliding windows
around 143 previous landmarks and other new views. None of the
1,681 directed comparisons matched exactly. Inspection of the
nearest images showed no convincing replay. This check can miss
edits, and a single observer can misread the meeting itself.

**What changed.** Freeze the 11 insertion intervals before measuring
audio. Use the ambiguous marks for sensitivity checks only. No new
recordings or human listening session were needed.
