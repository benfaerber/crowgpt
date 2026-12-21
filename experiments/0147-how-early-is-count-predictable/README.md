# 0147 · How early can we predict the number of caws?

**Opening pace predicts continuation better than the first instant of sound.**
The evidence supports an association. A crow choosing a total number in advance
remains an open hypothesis.

[Play the matched examples](http://127.0.0.1:8147/) · [Plan](PLAN.md) · [Forecasts](results.json) · [Second detector](audit.json) · [Physiology](../0148-why-do-caws-slow/README.md) · [Alternative stopping model](../0149-stop-by-time-or-count/README.md)

## Held-out American Crow recordings

On 16 December 2026 we tested four predictions on the existing 0138
recordist split. The 4,051 development sequences and 5,261 test sequences
come from disjoint normalized recordist names. We checked the decoded
audio hashes against the caches and extracted features from the original
waveforms. Some MP3s generated decoder warnings but the hashes matched.
The 0141 analysis had already established an association with length.
This follow-up tests forecasts on previously studied material.

| Audio used | Target | Test sequences | Accuracy vs commonest training class | Gain in bits with 95% interval | Holm p |
|---|---|---:|---:|---:|---:|
| First 100 ms | 2, 3, 4, 5, 6+ | 5,261 | 27.9% vs 27.5% | +.007 (−.017 to .030) | 1 |
| First whole caw | Same counts | 5,261 | 30.8% vs 27.5% | +.059 (.026 to .093) | .0028 |
| First two | 3 vs 4+ | 4,253 | 67.5% vs 64.3% | +.051 (.021 to .079) | .0028 |
| First three | 4 vs 5+ | 2,773 | 58.9% vs 61.2% | −.005 (−.038 to .028) | 1 |

Improvement is reduction in prediction log loss relative to the training
proportions. Give equal total weight to each recordist, bootstrap recordists
5,000 times and use 20,000 two-sided sign flips of the per-recordist gains
under symmetry. Adjust the four primary p-values by Holm. Accuracy uses
the most likely class. Comparisons restricted to exactly 2–5 events gave
36.8% after one complete caw vs 34.6% baseline.

The two main continuation tests require at least one further call in
both groups. Ranking AUC was .667 and .600. AUC describes how often positives
outrank negatives. A model can rank above chance but make overconfident
forecasts. Including sequences ending at the last input caw gives .707
and .646 AUC for reaching four and five. These easier questions allow
the sound of the last call to matter.

## What contributed

Each fixed 100 ms window starts at the 0138 boundary. Whole caws end at
their own segmented offset. We use spectral shape, relative dynamics and
duration where available. Timing adds only inter-onset intervals already
heard. Neither trailing quiet nor future notes enter the features. Received
level, duration with half-amplitude width, a background patch 300–200 ms
before the first event and pace alone were evaluated separately.
The standardized logistic model used C=.1. Segmentation and eligibility
use whole recordings, including future quality and quiet. This limits the
conclusions to the selected sample.

* Duration and half-amplitude width alone gained .065 bits for count.
  Background lost .026 and absolute level lost .002. The 100 ms order
  comparison in one file was 49.8%. The complete first call reached 54.4%.
* For 3 vs 4+, pace alone ranked at .654 AUC. Adding call shape gained
  .013 bits relative to pace (−.010 to .036). In 446 files containing
  both lengths, the faster start identified the longer run 60.3% of
  the time (55.5–65.0%, 228 recordists). For 4 vs 5+ this fell to 49.5%.
* Across all unequal count bins the simple faster-start comparison
  reached 60.3% within American Crow test recordings, 68.6% in recovered
  American Crow files and 64.6% on mixed video soundtracks. The full
  acoustic model was less portable. At 3 vs 4+ it gained .046 bits in
  recovered audio and lost .042 on videos.
* The second detector uses the trailing-energy rise method from 0143.
  Require preceding inactivity, two eligible pulses within 8 dB of one
  another and fixed follow-up long enough for five onsets. No later
  pulse quality gate. At a 1.20 s split the pace-only model reached
  .589 AUC for 3 vs 4+ over 10,214 runs. Within recordings the ranking
  was 55.9% (52.9–58.9%). At .95 or 1.50 s it was 57.0% or 56.1%.
  The corresponding 4 vs 5+ AUC at 1.20 s was .499. This check admits
  more unrelated noise events. Timing estimates depend on detection.

## Named Hooded Crows

Use the 360 clips from 0139 with 2–5 detected events. Group by bird,
date, location and recorder model. Among 167 clips in 62 groups with
different lengths, compare all 140 unequal pairs. Average first within
group, then within bird, then across birds. Ties count half.

**The faster opening went with the longer sequence 72.0% of the time**
(56.9–86.6%, descriptive bootstrap over eight birds). Excluding Necklace
and Half Dome gave 72.2%, but only 13 groups remained. For 3 vs 4+
alone the result was 65.9% (36.0–90.9%, six birds). Individual names are
observer attributions. Other callers can be heard and identity, family
and location may be correlated. The American Crow acoustic classifiers
transferred poorly to these named birds. The 72% is a comparison of
pace, not a general classifier accuracy.

## Run all three experiments

Use the same local snapshot and decoder versions as 0138, 0139, 0141 and
0143. The scripts keep private examples under ignored data directories.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp/mpl
py=pipelines/representation/.venv-birdnet/bin/python
"$py" experiments/0147*/measure.py
"$py" experiments/0147*/run.py
"$py" experiments/0147*/audit.py
"$py" experiments/0148*/run.py
"$py" experiments/0148*/audit.py
"$py" experiments/0149*/run.py
"$py" experiments/0149*/check.py
"$py" experiments/0147*/report.py
```

The optional viewer runs with
`python3 -m http.server 8147 --bind 127.0.0.1 --directory data/experiments/0147-how-early-is-count-predictable/report`.
The index also works directly with the WAVs beside it. Excerpts are
trimmed, level-adjusted and padded with 120 ms of silence at either edge.
Playback is for inspection. No responses are collected.

## What changed

Keep initial pace as a benchmark. Require any sequence-planning model
to beat a time-based stopping alternative in held-out recordings.
