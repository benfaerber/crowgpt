# 0269 · Does hearing the start of call three help?

**No improvement over timing.** Given the first two call lengths
and the first three start times, adding 120 ms of sound from each
call cost .035 bits per example. The test asks whether call three
is the last annotated sound. [0271](../0271-what-follows-the-cut/README.md)
checks the original recordings after the annotations end.

[Plan](PLAN.md) · [Locked comparison](LOCK.md) · [Results](results.json)

## Stop the recording at the decision point

There were 308 unique clock matches with three or more calls.
Use the first local peak matching the first two complete calls
and the third onset. This recovered 291 examples on 187 originals
from 72 people. Discarding all later waveform samples and repeating
the search gave identical measurements in all 291. The search
was within 30 ms of the all-call alignment in 277 cases, early
by more in 14, and never more than 10 ms late compared with that
estimate. Neither is an absolute time reference. The task assumes
an annotated start and the timing of three onsets. It does not
locate a sequence from a continuous stream.

## Forecast

Call three was last in 155 examples. The weighted ending rate was
50.1%. Use six folds with no recordist overlap, standardize from
training data and weight recordists equally, originals equally
within recordist and examples equally within original. All added
sound features compare call three to the first two. The time
model includes pace, its square, change in interval, mean call
length and its change. The target was unavailable to the feature
extractor.

| Inputs | Accuracy | AUC | Loss in bits |
|---|---:|---:|---:|
| Pace and curvature | .580 | .603 | .983 |
| Timing model | .601 | .617 | .991 |
| Timing and level | .561 | .557 | 1.026 |
| Timing and spectrum | .592 | .599 | .993 |
| Timing and both | .590 | .550 | 1.026 |

Only 33 of the 72 contributors benefited in log score. The
combined gain was −.0346 bits. A fixed-prediction bootstrap over
contributors gave −.069 to −.004. Deleting one person at a time
and refitting gave a wider jackknife interval of −.097 to +.027.
Both lower bounds had to exceed zero. The primary test failed.

For the 277 close registrations, the gain was −.034, or −.053
after refitting. It was −.032 on the conservative matches and
−.043 with all-call reference timing. With equal weight per
example it was −.0006. Within the same original, the timing and
combined models ranked endings correctly .675 and .687 of the
time in 90 overlapping comparisons from 22 recordists.
The result does not rule out other measurements or an effect
that only becomes apparent later in the call.

Run `measure.py` after 0268, then `run.py`. The cutoff checks
work on decoded PCM. The original codec and the earlier manual
selection of files can still influence the recordings.

**What changed.** Stop tuning an early third-call ending flag on
this sample. Keep the short-window sound features out of that
forecast.
