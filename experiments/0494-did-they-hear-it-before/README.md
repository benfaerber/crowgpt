# 0494 · Had the listener heard this sound before?

**Two out of seven listeners have relevant earlier starts
outside the selected days.** One has an earlier reversal
session and another an earlier expansion of the familiar
rule. These files let us repeat the analysis at first logged
exposure. The selected-day decision counts replicate exactly.

[Plan](PLAN.md) · [Results](results.json) ·
[First task](../0469-decisions-on-the-last-day/)

## The design

A new group of zebra finches could earn food by waiting
after one type of call. An interruption abandoned the trial.
The initial contrast was distance vs Tet in four birds and
Thuk vs Tet in three. The training set used four speaker
labels per type. The control added four per type under
the same rule. Another session kept the original stimuli
under their old rule and added four speakers per type
whose trials reversed the contingency. We call that the
reversal. An eighth listener without a control day was
excluded in the study and is kept separate here.

“Added” means outside the **type-specific** training speaker
list. The same voice label can occur in both types. The study
found that finches followed the trained category even for the
reversed stimuli. Novelty can be checked more strictly.

## One chronological record

* Of 157 files and 64,048 rows, five files totaling
  3,273 rows carry different subject IDs in filename
  and parent folder. They include two copies of a 959-row
  file. Set all five aside. Among matching IDs use the
  timestamps. One early file has 23 starts after midnight.
* The 40 selected files and 112 matching dated files have
  24,804 common starts, all fields identical. Another
  641 occur only in the selected files, a single control
  session. **10,526** occur only in the dated files.
  Union of both views gives **35,971** unique starts.
  On 594 early trials for listener 5 the speaker name is
  unavailable. A name or a file label is no guarantee of
  a distinct animal or waveform.
* Correctness and assigned contingency agree with the
  interruption flag. The reward flag is off on **466**
  eligible waits. A peck during feeder access can clear
  this flag. See [0507](../0507-eligible-without-food/)
  before drawing any inference about missing feedback. Also preserve 52 recorded
  interruptions with times over six seconds. No additional
  duration filter. Check against all **70/70** rows for
  17,450 selected trials in the decision summary.
* All 4,020 added reversal trials have the opposite
  assignment, and all 4,007 familiar trials the original
  assignment. The control had 2,308 added and 2,293
  familiar trials. Training had 4,822. These totals are
  for the seven listeners, before any new exclusions.

## What changes on the first logged day?

Listener 1 has **1,805 starts** under the reversal design
three days before the selected 2,005. All 160 basenames
match with the same assignments, including all 80 added
files. The reward flag was on for 91 of 175 eligible waits
in that earlier session. For listener 3 the first logged
control has 565 starts six days before the selected 336.
All 135 filenames in the selected session, including the
68 added ones, occur in that first control. Three control
dates precede the selected one. These are presentations
in the log. We cannot establish which were audible, why
days were selected or whether earlier exposure was noted
in separate methods materials.

On the **first** design date, none of the added filenames
or speaker × type combinations occurs on any earlier date
for the corresponding listener. Still, some of the added
speaker labels occur in **another** type earlier.

| Test | Added labels on first control, seen earlier | Added labels on first reversal, seen earlier |
|---|---:|---:|
| DC vs Te, four listeners | 1 of 7 per listener | 3 of 8 per listener |
| Th vs Te, three listeners | 3 of 7 per listener | 1 of 6 per listener |

Each number counts unique labels across both types. This
table includes unknown speaker codes. For first-voice tests
omit those and keep the first start per label in time order.

## Restoring the rule

A further day in the logs returns both call types to their
original assignments. Among the seven listeners, the counts
of distinct reversal files present again with the rule
restored are **80, 80, 9, 9, 80, 53, 62**. Each also
has 60–80 stable files. For listeners 3 and 4 another 63
files from previous sessions occur here but were absent
from the reversal. They should not be pooled with the
reversed files. No listener has a new filename on that day.

Run `python run.py` with 0469's verified local archive.
The order of the anonymous listener indices differs from
the first task, which involved different listeners.

**What changed.** Check the first dated appearance before
using an experimental phase as the first exposure. Test the
next day on the exact repeated files.
