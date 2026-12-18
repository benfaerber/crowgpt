# 0387 · Can the time scale distinguish partners from lookalikes?

In 0386 even errors often picked partners. Is partner information
strongest when **different calls** are close in time, when the same
sound resembles both birds, or simply when two voices are active in
the same part of the recording?

Use single detections only, one record at a time, no group, pair
or switch models. For the primary audio comparison use 0374's
weights for each bird given *one* detected interval. For observer
times use all individually marked non-song calls, as in 0340. No
adjustments based on these results before testing the extra dates.
This asks what the scores measure, not how to tune a mate classifier.

## Five clocks

For two different birds divide joint evidence by the geometric mean
of their activity totals over all recordings.

* **Same sound** for audio only. At each detection multiply the two
  voice weights. This is a counterexample to hearing two birds.
* **Within a second**. Between different detections with start
  separations greater than 100 ms and no greater than 1 s, multiply
  the voice weights. Count both directions. Do not require a
  detected change.
* **2–12 s**, **12–60 s** and **60–300 s** with the lower endpoint
  excluded and the upper included, using the same rule.

For each clock rank recorded partners against alternatives of the
mate's sex, averaged over mates per bird then over partnered birds as
in 0340. Also report unique first place among everyone, the two
colonies separately, concordance with the observer short clock and
within-recording results as sensitivity checks. For the latter
subtract the expected joint evidence under independent uniform times
given the two activity totals on each recording and duration, accounting
for the triangular lag distribution. This removes differences in
recording-level activity. It does not preserve within-file clustering.

## What would change the interpretation?

Primary contrast for the audio is the short clock versus the better
of the same-sound and 2–12 s clocks. To claim an advantage require
at least 5 percentage points, the difference positive in both colonies
and the lower limit of the 95% paired date resampling interval above
zero. Compare to the corresponding short versus 2–12 s difference
for named calls. Resample dates within colony 10,000 times, holding
model predictions fixed. A secondary comparison replaces detected
intervals by the local onset peaks from the independent 0385 model.
Keep the strongest evidence per voice and frame, then suppress peaks
on other frames within 100 ms of a stronger frame, to parallel the
same-sound control. Report sensitivity using only the strongest name
on a detection and the association between the different clocks.
Repeat unchanged on additional audio. These are association checks
on the same individuals. A short-lag advantage would still allow
co-location and shared triggers.
