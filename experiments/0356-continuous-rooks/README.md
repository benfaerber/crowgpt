# 0356 · What a listener can recover from continuous sound

**It picked a mate first for 5 of 16 rooks. Only 201 of 1,599
proposed caller changes had both names right.** A more forgiving
relationship score still cleared its threshold. It would be a mistake
to rely on that score without inspecting the errors.

[Plan](PLAN.md) · [Results](results.json) · [Marked clips](../0343-voice-check/README.md)
· [Change of source](../0350-repeat-or-switch/README.md)

## Start with 23.25 hours of unsegmented recordings

These 24 files on 18 dates contain 8,478 calls attributed to named
birds in the two colonies. Use all of the audio, including silent
time, unchecked portions, songs, unknowns and overlapping groups.
Test a detector on dates outside its training set. At inference there
are no human times, comments or identities. Voice identification uses
the colony roster and labelled examples from other dates. This is
retrospective and requires enrolled birds.

| Detection | A | B | Total |
|---|---:|---:|---:|
| Reference calls | 6,649 | 1,829 | 8,478 |
| Proposed calls | 10,794 | 2,309 | 13,103 |
| One-to-one matches | 5,120 | 1,289 | 6,409 |
| Precision | 47.4% | 55.8% | 48.9% |
| Recall | 77.0% | 70.5% | 75.6% |
| Median absolute start error among matches | 17 ms | 16 ms | |

To match, starts must be within 100 ms and at least one quarter of
the union of the two intervals must overlap. Closest starts get first
claim. Among unmatched predictions, 2,900 touched no label, 1,301
touched song, 730 group calls, 382 unnamed birds and 826 unchecked
time. Another 555 overlapped a named call without a valid match.
Counts are assigned once in priority order. Some unmatched predictions
could be real birds outside the reference task. All count as errors.

## From calls to pairs

Train voices on other days' marked calls with a one-second guard.
Among matched detections 58.1% of names were correct in A and 72.9%
in B. For all predicted changes within one second, also require a
0.5 score from 0350's change model trained on the other colony.

| What happened to the proposed changes? | A | B |
|---|---:|---:|
| Kept | 1,414 | 185 |
| One or both calls unmatched or outside the true 1 s window | 1,014 | 108 |
| Same bird called twice | 44 | 17 |
| Genuine change | 356 | 60 |
| Genuine and both names correct | 161 | 40 |
| Both names correct on actual partner links / all reference partner links | 30/333 | 2/42 |

Any call may participate more than once. Across all **1,273**
reference switches within a second, 715 had two detected calls within
the time limit. The accepted 416 real changes recover 32.7% of the
reference switches. Only 15.8% of all reference switches have both
names right.

## A relationship score can hide bad decisions

The following is the chance a mate outranks another candidate of the
mate's sex, averaged equally across paired focal birds, as in
[0340](../0340-social-timing/README.md). Normalize each link count
using all the predicted calls, even for the two rows splitting errors.

| Input | A | B | First among all candidates |
|---|---:|---:|---:|
| Observer, same recordings | 95.1% | 100% | 13/16 |
| **Continuous sound and the change check** | **71.7%** | **75.0%** | **5/16** |
| Retain only both names correct | 78.7% | 54.2% | 6/16 |
| Retain only the errors | 61.6% | 75.0% | 4/16 |
| No change check | 80.9% | 62.5% | 4/16 |
| Enrol on other days with a 50 ms guard | 77.3% | 47.9% | 4/16 |
| Level and channel instead of voice | 36.3% | 62.5% | 2/16 |
| Duration instead of voice | 49.7% | 62.5% | 3/16 |

The pooled primary score was 72.5% (p = .00987 on 99,999 partner
graph permutations preserving sex and colony). Scores deleting one
test date in turn ranged from 68.7 to 75.9% and 75.0 to 87.5%.
The primary ranking rule passed. B got no first choices right and
achieved the same rank from erroneous links alone. In A much of the
rank survives on the correctly recovered links. The split uses the
answer key and cannot be done in deployment.

## Reproduce

The audio manifest is fixed by digest. This experiment uses the
original cache from 0343. The network processes frames every 20 ms.
Each frame contributes levels in 96 bands relative to the strongest
band and to an estimated noise floor. Six dilated residual blocks
estimate call class, onset and offset. Calendar dates within each
colony are assigned cyclically to four folds. Every fold gets the
same 1,400 training steps. Inference in overlapping chunks reproduces
the full-sequence probabilities. Only the temporal detector requires
the deep learning environment. All steps use the CPU.

```sh
d=experiments/0356-continuous-rooks
torch=crowgpt/.venv/bin/python
py=pipelines/representation/.venv-birdnet/bin/python
"$torch" -m pytest -q "$d"
"$torch" "$d/stream.py"
"$torch" "$d/locate.py"
"$py" "$d/describe.py"
"$py" "$d/identities.py"
"$py" "$d/run.py"
```

Intermediates and four fitted detectors are cached under
`data/experiments/0356-continuous-rooks`. Use a fresh output directory
there for a full refit after changing a model or its training settings.
The code fixing event thresholds was committed before scoring.
Tests cover file boundaries, inference chunking, matching, overlap,
date exclusion, ignored regions and the denominator of link precision.

**What changed.** Measure precision of both identities before quoting
a social ranking from audio. The immediate use for the listener is
finding possible examples for review. Test any stricter selection on
audio from other dates before trusting it.
