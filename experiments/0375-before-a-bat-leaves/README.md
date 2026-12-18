# 0375 · Before a bat leaves

**The first 250 ms did little to identify a departure.** Comparing
encounters with the same two Egyptian fruit bats on the same day,
the early sound ranked departures above stays **52.0%** of the time,
against 53.2% for automatic timing. Using only earlier training dates
gave 48.0%. The pre-onset control deserves as much attention as the
sound during the interaction.

[Plan](PLAN.md) · [Scores](results.json) ·
[Earlier timing study](../../batgpt/experiments/0006-behavior/README.md)

## What changed

We obtained the original audio for all 1,715 interactions in the
267 matched groups. The earlier study used timing metadata on a
different forecasting split. We checked all 5,929 eligible records
against the original labels, the file hashes and bounds, and checked
the primary windows for duplicates, digital clipping and constant
samples. Each of the 1,715 windows was unique and passed. No file
was dropped for acoustic reasons.

For each group compare every fly or crawl outcome with every stay,
break ties evenly, then average within group. Give each group one
vote irrespective of how many calls it had. The 2,144 comparisons
reuse 376 departures and 1,339 stays over 104 dates. We matched
caller, recipient, treatment, day, recording channel and general
context. All animals were present beforehand. The outcome is the
recipient's subsequent action in the published video annotation.

Each of 71 fits excluded the date block and **both animals in either
role**, with 92 to 231 training groups. Fit a linear rule on differences
of group means, with columns scaled by training RMS. None of the animal
IDs, dates, later sounds or interaction lengths were predictors.
Of the 267 test groups, 124 scored above half and 26 exactly half.
Scores by block in time order were 50.5, 59.8, 47.7, 48.5 and 55.8%.
Two recipients accounted for 188 groups, scoring 55.8% and 50.2%.

| Sound or measurement | Groups | Matched score | 95% date interval |
|---|---:|---:|---:|
| **First 250 ms, spectrum** | **267** | **52.0%** | 47.9–55.9% |
| First 250 ms, timing | 267 | 53.2% | 48.4–57.9% |
| Level | 267 | 48.7% | 44.7–52.6% |
| Timing and level | 267 | 51.2% | 46.5–55.8% |
| 120 to 20 ms before onset | 250 | 56.6% | 52.2–61.1% |
| First 40 ms | 267 | 50.2% | 46.4–54.2% |
| First 100 ms | 267 | 48.9% | 44.0–53.5% |
| First 500 ms | 267 | 55.3% | 51.0–59.5% |
| Last annotated 250 ms | 267 | 52.7% | 48.6–56.8% |

These intervals resample dates 20,000 times with predictions fixed.
Refitting 2,000 times widened the primary interval to **44.2–58.1%**.
The primary score missed the planned 60% threshold. The date reversal
test gave p = .242 and shuffling outcomes within matched groups gave
p = .244. Both refit every fold. The gain over timing was −1.2 points
(−7.2 to +4.8). Restricting to a caller who stayed gave 53.5% on 216
groups. Requiring later detected voice gave 49.8% on 184. Comparing
only flights with stays gave 50.9% on 87 groups and only crawling with
stays gave 52.7% on 193 groups.

## The recording can give clues before the voice mark

A 100 ms window ending 20 ms before the first detected voice did
better numerically than the primary score on the same eligible
groups, 56.6% versus 50.9%. The paired interval for that difference
was −0.3 to +11.7 points. Training only on earlier blocks yielded
58.0% on 165 groups for this control and 48.0% on 178 groups for the
primary input. The windows were specified in advance, but these
secondary results have no correction for multiple comparisons.

The detector may miss vocal energy. Movement, recording conditions
and time within an encounter may matter. We do not have a timestamp
for the start of the movement. Even a successful forecast here would
require further evidence to identify the sound source or a listener
responding to a particular call. The present result does not
contradict reports of separation information in longer recordings.

## Reproduce

With the verified waveforms, digest list and annotation tables in place

```sh
d=experiments/0375-before-a-bat-leaves
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/measure.py"
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
```

Only the aggregate results are tracked. The local origin note records
the data sources and checksums. The calculation needs no network,
graphics card or live interaction with any bat.
