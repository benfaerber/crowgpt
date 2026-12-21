# 0208 · Learn when a spatial position is active

**The model passed the four planned targets in the reserved replay
test.** It estimates whether sound comes from a stereo position every
10 ms, using evidence at two time scales. It does not use a name,
species, pulse timing, call count or file position. It needs two
reference sounds per position. A changing direction remains a serious
problem in the natural data.

## Evaluation with references from outside the tested runs

| Sample | Files | Recall | Precision | True / recovered middle fraction | Spurious second train |
|---|---:|---:|---:|---:|---:|
| Grouped development | 79 | 81.7% | 90.6% | about 50% / 52.1% | 4/158 |
| Other contributors | 114 | 83.8% | 92.0% | 50.5% / 50.7% | 9/228 |

The held-out comparison used 684 overlaps. All onsets matched with
no extra event in 230. With examples from these very same notes,
a more favorable test on all 200 files, recall was 92.9% and precision
93.5%. The last column refers to runs of three false events 300–1,100 ms
apart on a solo input. Recovery here concerns the original detector's
marks on isolated recordings. The tracks can contain other sounds.

## Training

Use 0206 overlays plus the two original isolated clips per file.
Labels are intervals identified when the inputs were separate.
Templates pool the short-time phase, inter-channel level and
spectrum around strong moments of each position. Outside templates
use up to twelve separate source events at least one second clear
of the test runs. Positions were initially discovered over the
whole file. Only 79 of the 118 development files and 114 of the
200 reserved files had enough outside material. Features include
5- and 17-frame summaries of level, dominance, power after suppressing
the other direction, spectral similarity and local change.

The gradient-boosted classifier trains on one frame in four. Four
folds hold out contributors for development. Smooth probabilities
over four frames, threshold at 0.5, merge gaps under 80 ms and keep
100–780 ms spans. 0.25 gave more leakage and 0.75 favored the
middle of the other clock. The reserved test used only predictors
learned on contributor half 0. The model remained local to this study.

Run `prepare.py 0`, `run.py 0`, `prepare.py 1`, `run.py 1` in the
BirdNET environment after 0206. [Frozen choice](PLAN.md) ·
[Development](part0.json) · [Held-out results](part1.json)

**What changed.** Compare the same examples against the old method
and test the exact question of stopping. A good overall score can
hide opposite errors for different outcomes.
