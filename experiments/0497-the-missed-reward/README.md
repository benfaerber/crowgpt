# 0497 · The missed reward

**One finch kept passing up food on a distinct set of
distance calls after the rule changed back.** It interrupted
121 of 129 presentations that could now pay, including 38
of the first 40 distinct files. It interrupted only 3
of 131 presentations from a second set of distance calls
that were eligible all along. This is the strongest case
from [0496](../0496-an-exception-overnight/), selected
after seeing that contrast.

[Plan](PLAN.md) · [Checks and tables](results.json)

## Same files, changing decisions

For listener 5, four speaker labels with ten DC filenames
each always allowed food for waiting. Four other labels entered
the reversal session with the opposite rule. The next
morning all 80 DC files were eligible for reward again.
The bird could end a trial early or wait. Here are
**interruptions out of ten filenames** at each stage.

| Speaker label | First on reversal | Last on reversal | First on return | Last on return |
|---|---:|---:|---:|---:|
| Exception 1 | 5 | 10 | 10 | 10 |
| Exception 2 | 5 | 10 | 9 | 10 |
| Exception 3 | 5 | 10 | 10 | 10 |
| Exception 4, unknown | 4 | 7 | 9 | 8 |
| Stable 1 | 0 | 0 | 0 | 0 |
| Stable 2 | 5 | 1 | 1 | 2 |
| Stable 3 | 4 | 0 | 0 | 0 |
| Stable 4 | 3 | 0 | 0 | 0 |

Among the 40 exceptions, 20 went from waiting on first
reversal presentation to interrupting on first return,
one changed the other way. Among the 40 stable items
the counts were zero and 11. The difference thus grew
**75 percentage points**. On first presentation of the
two sets it was already 17.5 points. Splitting the eight
speaker labels into four and four, only the observed split
of 70 possible gave as large a change. Labels were not
randomly allocated, files can share sound fragments and
this listener was picked because of the outcome.

* The matched dated rows agree in time, action,
  contingency, reward, file and trial index with the
  1,004 training, 1,160 control, 3,070 reversal and
  1,275 return trials in one box. The return starts
  **15 hours 37 minutes** after the last reversal start,
  with no intervening starts for this listener in this
  task. All 80 DC basenames recur. The comparison uses
  the recorded assignment and behavior, without independent
  checks on the sounds delivered or food consumed.
* The earlier expansion with **different** newly added
  DC calls under the ordinary rule gave 15/115 interruptions
  versus 16/109 on familiar DC. Familiarity, voices,
  presentation rates and call acoustics all differ between
  the situations.
* On return, the first ten DC trials **per pool** had
  eight versus one interruption. The gap continued.
  Among 29 disjoint pairs of consecutive DC trials
  with different histories the bird interrupted the
  former exception 28 times and the stable item never.
  Restricting to first appearances gave **8/8 vs 0/8**.
  Pick pairs greedily as in 0496. Median recorded time
  to interrupt a former exception was 1.080 seconds
  with a six-second task window. All 121 were within
  that window.

## Could the bird find out?

Only **six** former exception files had a positive reward flag
on return, eight flags altogether. In six cases with a
later presentation of that exact file, the next one
brought five interruptions. The next different DC file
from that voice was interrupted 7/8 times. For the stable
files, all 40 had a positive flag and there were two interruptions
on 90 next presentations after such a flag. The program did
not log a positive outcome on an interrupted trial. A
strategy of interrupting thus left few opportunities to
discover the change. All eight waits on former exceptions
on return had a positive reward flag. One of 128 waits on
stable files did not. A peck during feeder access can clear
this flag. See [0507](../0507-eligible-without-food/) for
the timing check and limits of this measure.

The other type of call, Te, offers a sharp qualification.
The same bird interrupted **276/282** added Te trials
during reversal despite becoming eligible for rewards on
those. It rarely sampled that direction of the new rule.

## How general?

Change in interruption gap from first logged reversal to
first return on the same filenames, for the original
rewarded type, weighting speaker labels equally within
each group. Listeners 1 through 8 gave **+17.5, +12.5,
−52.8, +8.3, +75.0, +8.3, −21.7 and −5.8 points**.
Listeners 3 and 4 have only one returning exception label
each. Listener 8 lacked a control day. Even the positive
comparisons outside listener 5 are much smaller.

Run `python run.py` with 0494's verified archive.

**What changed.** The difference is large in one listener
and developed on repeated presentations. Keep actual
opportunities to learn the rule separate from number
of presentations. We still cannot tell from this contrast
whether the bird memorized files, recognized voices or
learned some other common sound cue.
