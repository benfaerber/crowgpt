# 0469 · What did each listener decide?

**Reproduced all 262 rows** of final-day decisions from the trial
logs. The published one-sided test agrees in all 131 comparisons.
This is the starting point for new questions about individual sounds.

In this experiment each zebra finch learned which of 11 call types
could earn food. Triggering the next trial meant that it gave up the
chance to collect a reward. Waiting earned food on the designated type.
An unrewarded example of a different type is called a *foil* below.
Waiting on a foil counts as an error under the task rule. It can have
many causes, including simply not responding.

## Checks

* From 245 scheduled listener dates, 242 had usable files. Skipped
  five files smaller than 500 bytes. Sorted 171,352 starts within day
  from 249 files. Read target, reward, decision, timing, filename and
  correctness, checked for consistency and compared the schedule to
  the actual rewarded type. Excluded 37,071 trials with the next start
  less than 500 ms away, then 1,343 in suspected runs of stuck keys
  (successive start intervals strictly between 6,000 and 6,500 whole
  ms, at least four such intervals or three in the final candidate
  run). Kept the last trial in each sequence.
* Of 132,938 retained decisions, 73,329 were on the last date of
  each test. The task changed at different times for different birds.
  One early session assigned to song in the calendar actually
  rewarded begging. All 787 starts (504 accepted) agree with the
  latter designation, 241 contradict the former. Flagged the day
  and retained the actual order for checking past presentations.
* 127/131 one-sided Fisher tests at 0.05 in the predicted direction.
  Two failures for aggression, one distress, one nest. Two-sided
  tests yield 128, including one significant effect in the **wrong**
  direction (39/94 interruptions on targets, 72/297 on foils).
  These are reproduction checks on the authors' chosen dates.
  The birds were trained and had multiple attempts.
* 49 source labels, including four labels containing “Unknown”.
  38,081 distinct basenames. 22,151 occurred for multiple birds
  and 18,404 in multiple test boxes. Keep the whole name, including
  the detail after caller and rendition number. Files can be built
  from overlapping examples. Without the audio we cannot verify
  equality of waveforms or acoustic independence of different names.
* First presentation means first **logged basename** for the listener
  anywhere in the behavioral archive, even a rejected trial, another
  target, or a date outside the analytic sample. The latter search
  identified 2,342 in-sample presentations with earlier or same-date
  matches. Different names can still contain familiar material.
  Two additional listeners have test logs outside the analytic sample.
  We have checked only their design and file format here.

## How much can we test?

After setting the disputed date aside, 66,478 accepted first
presentations were foils. Of those, 13,488 shared both target type
and foil basename with at least one other listener. For 66,337 at
least one other listener had the same target, foil type and source
label. Comparisons across different test boxes can also exclude
all trials from the same listener, since each used one box.

[Plan](PLAN.md) · [counts](results.json) · [reader](listening_log.py).
Run `python run.py` here with NumPy, SciPy and the local research
archive under `data/research/outside-finch-call-meaning`. The origin
note and trial ledger remain local. The public results contain counts
only. The reader checks the input hash, interprets dates literally,
runs no study scripts and never unpickles data.

## What changed

We can match decisions on previously unseen filenames across birds
and check whether yesterday's reward influences a new task. Use the
actual trial order including skipped presentations. A last-day table
alone would lose most of that history.
