# 0146 · What survives on the phone?

**Useful for searching. Too little evidence for a field accuracy claim.**
See the [research summary and run order](FINDINGS.md), [plan](PLAN.md)
and [aggregate results](results.json).

Read the first available audio file of each retained app capture from
the local field database in read-only mode. No generated or imported
examples. The 29 captures include two with a marked begging span. Apply
the same American Crow head as 0142 separately to each three-second
window. Rank files by their peak score. The two marked recordings ranked
first and fourth. In both the peak window overlapped a marked span.
Mean scores ranked them first and second. Longer recordings get more
opportunities to score high on the peak metric.

Capture 104 had nine overlapping windows out of 22, and 116 had 14 of
39. Both recordings have been studied before. The evaluation only asks
how well the score locates existing labels. Missing labels are common.
The private ranking, including timestamps, is in the ignored experiment
cache as `review.json`. No annotations or services changed.

The 0143 forecast produced 87 decisions in seven recordings. Pooled AUC
rose from .599 to .637. Only four runs qualified for the retrospective
timing comparison without a species gate, and three slowed. This
denominator cannot establish field replication.

## Evidence browser

`report.py` builds a local, offline-capable page in the ignored experiment
directory. It includes all eight exact date/site/recorder matches from
0142. Choose the file closest to each cell mean, then excerpt up to six
seconds around a loud passage. Waveform heights use square-root peak
amplitude per display bin. Vertical ticks mark detected onsets. For timing,
choose high-contrast examples in each direction from the Xeno-canto test
subset. For counts, choose median-duration clips from one named bird
among examples agreeing with the counting rule. These examples illustrate
the analyses. They are unsuitable as a fresh test set. Only archive
excerpts appear, with recordist, recording number and license. The phone
section contains timestamps only.

## What changed

Keep a ranked review list. Treat peaks in unmarked windows as leads.
Leave user-facing automatic labels and playback behavior unchanged.
