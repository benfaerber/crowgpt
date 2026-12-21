# 0207 · Relaxing spatial dominance

Use the two original 0206 audio tracks as calibration examples.
Compare seven approaches to recovering simultaneous events, including
projections that cancel a sound with a known stereo phase and level.
The simplest successful alternative keeps the original weighted
frequency bins and drops the requirement that the selected sound
dominate the mixture at every moment.

| Loose spatial weights | Recall | Precision | Whole pair recovered | Middle fraction | Single tracks with ≥3 opposite detections |
|---|---:|---:|---:|---:|---:|
| Development | 82.8% | 88.2% | 218/708 | 47.1% | 85/236 |
| Check | 86.5% | 89.3% | 418/1,200 | 43.7% | 180/400 |

On development this was the method reaching the desired precision,
recall and phase ranges with the fewest false opposite runs. Most
of the extra detections in the isolated controls arise because a
level threshold is set separately for each side even if that side
has only weak leakage. The primary phase target was missed on check.
A three-detection count here does not require regular spacing.

Run `run.py 0` and `run.py 1` with the BirdNET environment after
0206. [Choice before evaluation](PLAN.md) · [All seven development
methods](part0.json) · [All seven check methods](part1.json)

**What changed.** Keep the spatial weights as features. Learn to
recognize residual leakage explicitly, using both solo and mixed
recordings from other contributors.
