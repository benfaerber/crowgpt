# 0352 · Given a quick change of caller, is it the partner?

Test for information in a call about who follows, conditional on a
quick change. Written after 0340–0343, and after counting next-caller
categories in the sound subset. We know that timings can recover social
links. Here we try to hold caller, session, recent history and recording
geometry constant. This is not an independent biological replication.

Use each named opener from 0343 if the very next annotation is a
different named non-song caller starting 0–500 ms from its end. Label
the outcome as within or outside the published pair or triad. Retain
files and callers with both outcomes. A has 44 matched groups with
138 within, 182 outside. B has only two groups (2 and 5). B cannot
resolve the question.

A's main score compares a within-group example against an outside
example for the same bird in the same file. Average pairs per file
and bird, then files per bird, then birds. Test one whole date at
a time using other A dates. Use ridge logistic regression on feature
differences, penalizing 0.01 times half the squared norm in mean
natural log loss. Standardize on training records alone, divide each
feature block by the square root of its width. Give the two orders
equal weight. Report gain in bits as well as ranking. Compare

* history of calling by self, mate and others (counts at 1, 5, 30 and
  120 seconds, time since last call capped at five minutes), channel
  levels, microphone, nearest quiet segment levels and call duration,
* these plus the opener's spectrum and bird embedding,
* these plus the quiet segment's spectrum and embedding,
* opener sound alone including duration, and quiet segment alone.

Only count an acoustic lead if the added sound improves average
ranking and log score over both the baseline and the added background,
with positive 95% intervals on both gains from resampling dates and
birds. These condition on fitted predictions. Later sensitivity checks
include deleting a whole social group from training, removing explicit
joint activities, shorter and longer delays, using only the beginning
of the call, and a control for the most recent partner call. If
observations are sparse, report that. The quiet segment can lie later
in the file and is a recording check. No score here is an online
forecast unless it uses strictly past measurements.

Distinguish prediction from an addressed signal. A cue in the first
bird's sound can result from what it sees, the ongoing interaction,
the listener's proximity or annotator decisions.
