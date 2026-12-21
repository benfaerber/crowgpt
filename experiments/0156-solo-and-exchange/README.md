# 0156 · Does a crow vary its calls more during an exchange?

**We could not establish that it does.** For two named Hooded Crows, only
8 of 25 sequences scored above the solo mean for that bird and call count.
A single reply explains most of the positive average among answering birds.

[Plan](PLAN.md) · [Role assignments](roles.json) · [Results](results.json) · [Video](../0157-visible-company/README.md) · [Stereo and mixtures](../0158-two-sources/README.md)

## Following the same bird

Use the 28 clear cases in [0150](../0150-when-does-the-partner-enter/README.md)
where the opening count agrees with the description. Keep a train of
3–5 notes attributed to Necklace or Half Dome, including cases where only
one bird is named. First three opening notes must precede the responder by
at least 350 ms from the third onset. A reply must begin more than 60 ms
after the last opening offset. Use 0150 opening marks and estimated reply
starts from spectrograms in 10 ms ticks. The assistant selected readable
trains without an independent rater. Faint or confused replies such as
07, 19 and 22 and the overlap in 12 do not provide usable answers.

Use [0139](../0139-named-crows/README.md) solo descriptions and detected
trains of 3–5 notes with at most 1.5 s between onsets. Align all first
three starts to a 12 dB rise from below the local peak threshold. Search
from 100 ms before the mark to the peak within the following 300 ms.
Allow at most 150 ms displacement. Match on bird and count. Use the same
site and device whenever they provide at least two controls, otherwise use
all eligible controls. Average each reference pool before taking differences.

Measure the first 120 ms at each aligned start. Use the six relative
loudness features and development scales from
[0154](../0154-hearing-a-pause/README.md). For each feature subtract
the mean of the other two calls from this one, take the absolute value
and divide by its scale. Average across features and calls. A larger
score means more variation in the shape of the loudness profile.
Peak level itself and unevenness of the two intervals are secondary
outcomes. The video and stereo studies use the original pulse windows
at +20 to +140 ms. Compare changes within each study.

## Estimates

20 exchange recordings on 16 dates supplied 25 sequences, matched to 188
distinct solo recordings. Use 5,000 draws of independent exponential
date weights, shared across all appearances of a date in both groups.
These exploratory 95% intervals condition on the birds and observer.

| Exchange minus solo | Trains | Difference | 95% interval |
|---|---:|---:|---:|
| Overall, 0.378 versus 0.354 | 25 | +0.024 | −0.060 to +0.155 |
| Same site and equipment required | 21 | +0.005 | −0.082 to +0.148 |
| Opening | 15 | −0.037 | −0.101 to +0.024 |
| Reply | 10 | +0.116 | −0.033 to +0.388 |
| Necklace | 12 | +0.073 | −0.061 to +0.320 |
| Half Dome | 13 | −0.022 | −0.087 to +0.036 |

In an influence check, omitting each file in turn gave overall differences
from −0.033 to +0.038. Case 37 contains both roles. Necklace's reply
scored 1.500. Omitting that file gives −0.003 for the remaining nine
replies. The main estimates retain it. Alternative 9 and 15 dB thresholds
gave +0.050 and +0.038. Timing unevenness increased by 7.6 ms (−5.6 to
+17.5) and peak range fell by 0.44 dB (−0.83 to −0.05). These checks
share data and have no correction for multiple comparisons. A description
of one caller cannot establish that the bird was alone.

## Reproduction for 0156–0158

Use the existing local corpus, 0109 head, 0119 windows, 0126 audio,
0129 index, 0139 features, 0150 marks, 0151 splits and 0154 features.
Use Linux with fork workers, FFmpeg and the project audio environment.
Review files are fixed analyst inputs. The sheets regenerate the material
they refer to. Run from the repository root.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
g=experiments/0156-solo-and-exchange
h=experiments/0157-visible-company
j=experiments/0158-two-sources
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
"$py" "$g/run.py"
"$py" "$h/run.py" --extract
"$py" "$h/sheets.py"
"$py" "$h/sounds.py"
"$py" "$h/audit.py"
"$py" "$j/run.py"
"$py" "$j/archive.py" --extract
"$py" "$j/robust.py"
"$py" "$j/report.py"
python3 -m http.server 8156 --bind 127.0.0.1 --directory "data/$g/report"
```

The [local report](http://127.0.0.1:8156/) embeds excerpts and stills.
It shows named cases 37 and 61, four selected video comparisons, and
mixtures near the 10th, 30th, 50th, 70th and 90th percentiles of the
score change. The examples illustrate the results and collect no grades.

**What changed.** Keep individual identity and number of calls matched.
Do not interpret variation as evidence that a crow is responding to a partner.
