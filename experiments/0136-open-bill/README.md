# 0136 · Can a classifier recover more open bills from silent video?

**No clear improvement at the planned precision.** The trained classifier
found 349 of 802 marked-open frames (43.5% recall, 79.9% precision).
The original 0135 detector found 345 (43.0% recall, 80.4% precision).
Both matched 22 of 66 opening events at both boundaries.

![Every held-out frame in the 43 clips with a marked opening](openings.png)

## Data and evaluation

The [plan](protocol.md) preceded fitting. The 0135 reference is one AI
reviewer's reading of silent, low-resolution strips. Of 75 strips, 17
were unreadable. We used 58 recordings from distinct uploader groups
(51 frames each, 2,958 frames total). Of these, 43 had at least one
visible opening and 15 had none. A negative label means no marked gap.
Some negatives can reflect occlusion, poor resolution or leaving the
view. Different uploader IDs cannot guarantee different individual birds.

We excluded five overlapping uploader groups from earlier head-location
training, leaving 68 two-bird recordings. The 0135 detector with this
refitted locator is the primary control. We also reproduced the original
0135 scores. No 0135 review positions, audio, frame indices or call times
enter the automatic classifier. The footage itself was selected around
candidate sounds and screened for visible profiles in 0135.

Each frame supplies 69 visual features. The model considers bill shape,
contrast between dark edges and a lighter gap, other candidate locations,
and how evidence varies across nearby frames and the rest of the clip.
It uses future frames and runs offline. A 192-tree Extra Trees classifier
learns from the marked frames. In each of five outer folds we withheld
whole recordings. Four inner folds chose a cutoff using only outer training
clips, targeting at least 80% precision. Cutoffs ranged from .49 to .59.
Both methods bridge a one-frame hole and drop one-frame openings.

## Held-out results

| Method | Open frames found | Precision | Recall | Events matched | False alarms on 15 negative clips |
|---|---:|---:|---:|---:|---:|
| 0136 trained | 349/802 | 79.9% | 43.5% | 22/66 | 2 |
| 0135 rule with same locator | 342/802 | 76.0% | 42.6% | 20/66 | 6 |
| Original 0135 | 345/802 | 80.4% | 43.0% | 22/66 | 3 |

The classifier gained 49 marked frames and lost 42 relative to the
same-locator control. The recall difference was +0.9 percentage points
(95% paired clip bootstrap −4.4 to +6.2). Against the original detector
it was +0.5 points (−5.2 to +6.5). The intervals resample whole recordings
10,000 times with predictions fixed. Precision fell just below the target
and neither recall interval ruled out zero. Pooling frames gives longer
events more weight. Event scoring requires one-to-one matches within
120 ms at both ends.

Scores did a better job of ranking frames across thresholds. Average
precision was .680 for 0136, .516 for the same-locator control and .543
for the original. That metric summarizes the ranking across cutoffs.
The fixed decision rule still missed most marked frames.

**Transfer check.** Training and calibrating on just the 47 older solo
recordings gave 52/182 marked frames on the other 11 readable recordings
(28.6% recall, 68.4% precision). The same-locator control also found 52.
The original detector found 53. All 11 had already appeared in 0135.

**Audio check after training.** The classifier matched both sound
boundaries within 120 ms on 8/75 clips, compared with 7 for the control
and 9 for the original. The 17 unreadable clips were scored by the final
model, which had never seen them. The other scores were out of fold.
Matching a segmented sound does not establish which bird made it.

See [results.json](results.json) for all measurements and the selected cutoffs.

## Where the misses occur

The [post-hoc audit](diagnostic.json) found 363 of the 453 missed frames
in 20 clips where the classifier never overlapped a marked opening.
On 194 missed frames the hinge fell outside the review strip or the
locator had very weak evidence. The same applied to just one of the
349 detected open frames. This association is partly expected because
the model uses locator evidence.

A separate [AI placement check](placement.json) looked at the midpoint of
the longest opening in each positive clip with classifier outputs hidden.
In nine cases the hinge was visibly off the bill. All nine had zero overlap.
Seven positions were ambiguous. Even among the 27 judged close to the bill,
eight clips had zero overlap. This check samples just one frame per clip.

In an [exploratory assisted run](assisted.json), we restricted hinge
candidates to the 110 × 90 px region marked in 0135 and repeated the
same training and calibration procedure. This recovered two clips and
lost none, reaching 47.0% recall, 82.1% precision and 25/66 event matches.
It uses the reviewer's crop as extra information. It is a diagnostic
and is excluded from the automatic results.

## Local reproduction

From this directory on Linux with the existing 0133 and 0135 local caches,
FFmpeg and the CPU environment used by 0135, run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=../../pipelines/representation/.venv-birdnet/bin/python
sha256sum -c frozen.sha256
"$py" track.py
"$py" appearance.py
"$py" run.py
"$py" inspect136.py
"$py" diagnostic.py
"$py" assisted.py
/usr/bin/python3 plot.py
"$py" -m unittest -v test_bill
```

For a short, square crop of one bird, use `"$py" classify.py crop.mp4`.
The command ignores the soundtrack, accepts up to 10 seconds of video,
and emits 25 Hz scores and candidate intervals in milliseconds. The end
time is exclusive. Scores are uncalibrated. Load only the locally trained
model files. Those files and recording-level outputs stay in the ignored
`data/experiments/0136-open-bill/` directory. The final model uses all 58
readable recordings and a cutoff of .59. Never assess it on its training
frames as if they were new data.

## What changed

Keep the trained scores for offline review prioritization. Leave automatic
caller ID unchanged. The next useful check is to re-examine the 20 missed
clips at native resolution and mark the bill tip, hinge and visibility
on a few frames per clip. That would help separate tracking errors from
ambiguous visual labels before training a larger model.
