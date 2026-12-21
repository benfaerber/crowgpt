# 0137 · Where are the eye and bill tips?

A two-pass detector placed **both bill tips within 10 pixels on 78/90
held-out stills**. The second pass cut median projected opening-angle
error from 17.5° to 8.1° on 44 marked openings. Eye localization reached
30/43 (69.8%), just below the planned 70% minimum. The improved angle
measurement is exploratory. The detector still produces too many false
openings for caller identification.

[Open the local viewer](http://127.0.0.1:8137/). The panels show the same
silent clip with first-pass and refined predictions. Use **Jump to reference
points** to see the white circles where an annotation exists. The opening
clip S155 illustrates a successful refinement. Use the selector to inspect
any of the 58 held-out recordings. No grading or uploads are involved.

## Evidence and limits

One AI reviewer marked visible landmarks on 101 source-resolution stills
from the 58 readable 0135 recordings. Each contributed the midpoint of
its longest unmarked span and, if available, the midpoint of its longest
marked opening. The images were shuffled and displayed without sound,
call cues or earlier marks. This is a selected set of mostly side views.
Both readings are AI estimates. Differences between recordings do not
guarantee different individual birds. These data cannot distinguish
calling, feeding and other causes of an open bill.

Of 92 stills with tip marks, two placed the bill beyond the fixed crop.
The scorer ignores individual points outside the crop. This left 90 tip
pairs, 43 eyes and 44 mouth corners. A shared tip represents a visibly
closed bill. On 14 of the 90 in-crop pairs the still reading disagreed with
the earlier low-resolution strip reading, versus 15/92 before clipping.
We preserved both. In [points.txt](points.txt) columns are one-based still
index, eye, upper tip, lower tip, mouth corner. Pairs use x,y on a 100 × 80
grid. A dash is missing and an equals sign repeats the upper tip.

The eye is not the pivot of the bill. The angle reported here is the
two-dimensional angle between lines from the marked mouth corner to the
tips. It depends on pose and projection. It cannot measure true joint
rotation. The model always produces four positions even on occluded
frames. The viewer shows these raw estimates to make failures visible.

## What we trained

The [primary plan](protocol.md) preceded fitting. We matched the five
0136 folds, withholding each recording and its uploader from training
and scoring every still and strip exactly once out of fold. Only silent
bird crops enter the network. Timing and the original marks influenced
which frames were annotated. Neither a timestamp nor a manual point is
supplied at inference.

A small convolutional network predicts four spatial heatmaps from a
160 px view of the full 224 px square crop. Training ignores missing
landmarks and randomizes position, zoom, mirror direction, rotation and
intensity. The model averages original and mirrored predictions and
estimates subpixel positions around each heatmap peak.

The initial model placed tips too close together. The [second experiment
within this study](refinement.md) uses a 64 px square at the original
crop scale. Training patches are centered around training tip labels and
randomly perturbed. At test time the full model's predicted midpoint
determines the patch. This second network refines both tips and the mouth
corner. We designed it after inspecting the primary result, so an
independent replication is still needed.

| Landmark | Marked stills | First pass within 10 px | Two passes within 10 px | Refined median error |
|---|---:|---:|---:|---:|
| Eye | 43 | 30 | 30 | 7.3 px |
| Upper tip | 90 | 77 | 82 | 1.7 px |
| Lower tip | 90 | 74 | 79 | 1.6 px |
| Mouth corner | 44 | 38 | 39 | 2.5 px |
| Both tips together | 90 | 72 | 78 | — |

Of the 44 clearly separated pairs, the refined model placed both tips
within tolerance on 36. It did so on 42 of 46 shared-tip stills.
Mean absolute separation error fell from 5.30 to 2.60 px. Always
predicting a closed bill scored 5.18 px. Refined separation distinguished
open from closed stills with ROC AUC .878, up from .690. Median reference
angle was 31.0° versus 24.7° predicted after refinement.

See the [primary results](results.json), [refinement results](refined.json)
and [paired checks](checks.json). A post-hoc recording-level bootstrap
of mean absolute error reductions gave 1.5–4.9 px for separation and
6.1–15.7° for angle (95% intervals, 10,000 draws). The angle check has
39 recordings. Intervals condition on the predictions and omit uncertainty
in point placement and model selection.

## What happens over time?

Across all 2,958 frames, the diagnostic rule calls a bill open when its
tips are at least 5 px apart. It bridges one-frame holes and requires two
samples. The comparator uses the original 0136 training-selected cutoffs.

| Held-out approach | Precision | Recall | Matched openings out of 66 | Audio matches out of 58 |
|---|---:|---:|---:|---:|
| 0136 classifier | 79.9% | 43.5% | 22 | 8 |
| Full bird landmarks | 50.9% | 28.1% | 11 | 5 |
| Refined landmarks | 59.9% | 59.4% | 29 | 13 |

Visual event and audio matches require both boundaries within 120 ms.
The refined model overlapped an opening in 11 of the 20 clips missed
entirely by 0136, while losing one previously covered clip. It produced
109 proposed events versus 48 and triggered on 8 of 15 no-opening
clips versus 2. Its event precision was 26.6%, down from 45.8%.
The audio comparison is secondary and uses only the 58 readable clips.
Extra proposals create extra chances to match. In the 0135 random timing
check, expected matches rose from 2.81 to 7.14. No audio was used to
train the networks or adjust the gap threshold.

## Reproduce locally

From this directory on Linux with the original corpus, FFmpeg, the 0135
crops, 0136 split cache and the local CPU PyTorch environment available,
run the following. The split and annotation order are checked against
the original sample. The montage, model weights, per-clip predictions
and web assets stay under the ignored data directory.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
py=../../crowgpt/.venv/bin/python
sha256sum -c frozen.sha256
sha256sum -c refinement.sha256
"$py" sample.py
"$py" contrast.py
"$py" fit.py
"$py" zoom.py
"$py" run.py
"$py" check.py
"$py" -m unittest -v test_137
"$py" viewer.py
python3 -m http.server 8137 --bind 127.0.0.1 --directory ../../data/experiments/0137-bill-landmarks/viewer
```

To analyze a new square single-bird crop of up to ten seconds, run
`"$py" infer.py crop.mp4 > landmarks.json` after fitting. The offline
command ignores audio and returns 25 Hz point coordinates, local peak
mass, separation, projected angle and half-open candidate intervals in
milliseconds. Peak mass measures concentration of the heatmap, not
visibility. Fold 0 models use all training data and are for new clips
only. The viewer uses folds 1 through 5.

## What changed

Use the close-up pass to inspect bill motion on side views. Keep the
0136 classifier as the higher-precision comparator. Before relying on
angles for caller ID, collect independent point and visibility labels
on difficult frames, including feeding and off-camera calls. No field
behavior changed.
