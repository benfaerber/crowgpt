# 0204 · Are two sound sources closer in pace during overlap?

**The primary contrast reversed across American Crow splits.**
An apparent preference for the center of the interval was reproducible
but also occurred in artificial mixtures in [0205](../0205-unmixed-duets/README.md).

Select 0197 runs of at least three notes, with successive starts
300–1,100 ms apart. Require two starts inside the opposite run.
Compare absolute differences in mean spacing with nonoverlapping
alternatives in the same file that keep one run fixed. Positive gain
means closer pacing during overlap. Average first within recordings
and then across contributors. The intervals use exponential contributor
weights. Two streams may be different aspects of one source.

| Split | Overlaps | Matched contributors | Gain in ms, 95% interval | Middle half |
|---|---:|---:|---:|---:|
| American Crow development | 36 | 19 | +44 [−3, +90] | 74% |
| American Crow check | 11 | 5 | −51 [−100, −16] | 78% |
| Other species development | 37 | 19 | +9 [−30, +46] | 73% |
| Other species check | 40 | 15 | +35 [−6, +83] | 78% |

Matching the number of calls reduced the development advantage to
10 ms. Shifting the entire second stream independently in each file
gave a median middle fraction around 49% across 999 repetitions.
Each observed fraction was above all shifts. A displaced list of
events misses the loss of detections during collisions.

The audit sheet contains 29 files with at least three consecutive
middle placements. Several markers occur in gaps beneath one
dominant train. Two files appear to be excerpts of the same event.
This is a caution about treating the stereo signatures as birds.

Use the BirdNET environment after 0197 and 0201. Run `run.py` with
`main0`, `main1`, `other0`, `other1`, then `placebo.py` and
`inspect_pairs.py`. [Design](PLAN.md) · [Shifts](shifts.json)

**What changed.** The timing control must start with audio and reproduce
what the detector could observe.
