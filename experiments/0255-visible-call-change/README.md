# 0255 · Do extra bands track visible requests?

**The association with the display survived matching on volume.**
Within a 1 dB difference from the same video, the score picked
the directed display .590 of the time (95% interval .533–.648).
That is a weak clue for any single case. We found little improvement
on the existing learned score.

[Plan](PLAN.md) · [Results](results.json) · [Acoustic rule](../0254-between-harmonics/README.md)
· [Later checks](AUDIT.md) · [Non-overlap](audit.json) ·
[Frequency controls](specific.json) · [View examples](../0264-crow-notebook/README.md)

## Paired test

A directed display in 0238 and 0241 means a crow-like bird
repeatedly fluttering or gaping toward another bird, according
to the [silent review](../0238-silent-solicitation/RULES.md).
The areas around contact were studied in 0250 and some of their
sounds were already inspected. Both video sets were previously
used with other features. The measure, inclusion criteria, combined
test and required direction on both sets were specified before this
transfer. The one AI reader could miss a behavior. Another bird
or background sound may be responsible for the audio.

Take 450 ms wholly inside a marked display or comparison period
at 100 ms steps. Each side needs four distinct eligible patches.
The nominal grid is the same as 0241. Comparing all pairs within
1 dB gives 19,689 pairs from 1,993 active and 2,003 comparison
windows. These are overlapping measurements. Average ranks
within clips, then uploaders, then across uploaders. Give ties
half credit. Intervals resample uploaders 20,000 times.

| Comparison | Videos | Uploaders | Band score | Reviewed classifier |
|---|---:|---:|---:|---:|
| First set within 1 dB | 20 | 17 | .630 | .609 |
| Second set within 1 dB | 27 | 26 | .564 | .617 |
| Pooled within 1 dB | 47 | 43 | .590 | .614 |
| All pairs, no level restriction | 53 | 49 | .712 | .816 |
| Within 0.5 dB | 42 | 38 | .581 | .597 |
| Within 0.25 dB | 41 | 37 | .554 | .599 |
| Level and generic activity | 41 | 37 | .592 | .591 |
| Level, main bands and duration | 38 | 35 | .581 | .576 |
| All these controls together | 34 | 31 | .562 | .584 |
| Level and reviewed score | 39 | 35 | .556 | .535 |

28 of 43 uploader groups ranked displays higher. The one-sided
rank sign flip over uploader groups gave p = .00193 and the
sign test p = .033. The second set on its own has an interval
including chance (.493–.636). Mean band score rose by .0406.
The generic crow score ranked .568, level .545. Paired differences
from either baseline have intervals crossing zero. Including the
new score in logistic calibration fitted on separate audio labels
improved the reviewed score's rank by only .004 (−.018 to +.024).
The primary passed. It does not show that the feature is sufficient
or that an unaided detector could find rare displays.

## Redundancy and timing

Taking every fifth patch left 11–14 uploaders depending on the
grid offset and ranks .508–.583. We followed up by maximizing the
number of non-overlapping matches, breaking ties by minimum
total level discrepancy. Both ends of a pair occupy five 100 ms
slots. This removes all direct audio reuse. The 333 remaining
pairs in 47 clips gave .576 (.493–.656), or .599 (.522–.672)
in clips with at least three pairs. Averaging 300 random greedy
non-overlapping assignments within each clip gave .589.
Equal weight to every endpoint gave .580.

Balancing which side is louder exactly by sign within each clip
gave .574 within 1 dB and .559 within 0.1 dB. The latter interval
is .487–.631. Applying the measured audio time correction gave
.588. Excluding 250 ms near edges gave .553. In clips without
apparent contact the estimate was .615.

Circularly displace both sets of marks together by at least 2 s
from alignment. Redo the same 1 dB matching on each shift. Average
over eligible shifts and clips within uploader. The 9,901 eligible
offsets gave .485. The aligned advantage was .105 (.038–.175).
This also displaces the marks from other activity. The short
lag sweep in the main results shows broad timing around zero.

## Is the position between bands important?

With the same main band search and threshold, moving the four
centers one eighth of a spacing lower gave .520. Higher gave
.507. Subtracting their mean from the central proportion before
ranking gave .580. Keeping just the low two midpoints gave .584,
just the upper two .506. An independent calculation of normalized
autocorrelation at twice versus once the fitted period gave .569
using an alternating-cycle flag. Changing the joint threshold to
1, 2, 4, 6 or 8 dB gave .535, .562, .572, .549 or .545 respectively.
These controls use the same clips. They cannot establish that
individual birds attend to the extra bands.

Run `sounds.py`, `run.py`, `audit.py` and `specific.py` after 0241,
0242 and 0254. The main and check implementations agree on the
center score. The visual marks have about a quarter second of
uncertainty, sometimes more.

**What changed.** Use the score to point to specific parts of
a recording in labeled diagnostics. Keep the learned classifier
as the current comparison. There is no reason here to change a
field model or infer feeding success.
