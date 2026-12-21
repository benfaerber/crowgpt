# 0132 · Which of two visible birds called?

**Experimental only.** The ranker learned something about call timing. It
agreed with one blind visual reading on **11 of 20** interpretable pairs.
The exact 95% binomial interval is 32–77%. The evidence does not establish
caller identification above chance.

## What was tested

The [protocol](protocol.md) was written locally before fitting or reviewing
pairs. It follows a single-bird pilot that found a small rise in apparent
box area near a segmented caw. The pilot guided feature selection, so even
the solo test set is an internal check.

The 0126 audio windows supply onset and offset. The 0129 index supplies
the tracks. Each 100–600 ms candidate sits inside a low-crowd window.
Each bird must be tracked continuously for nine frames at 5 Hz. The tracker
counts visible objects. It can overlook another bird or track one twice.
The species and crowd filters are model estimates.

For each track, FFmpeg samples 41 grayscale frames at 25 Hz around the
audio midpoint. Each 224 px square stays fixed for the 1.64 s clip. The
19 features in [run.py](run.py) measure box width and height, changes in
dark pixels, and motion in the center, outer part and rim of the crop
around the call onset, middle and end. No beak or throat landmarks were
trained. A logistic ranker compares the real time to ±400 ms shifts in
the same track, in both orders with equal total weight per uploader.
The working assumption that a lone visible bird made the sound is noisy.

## Timing results

All 73 two-bird uploader groups were excluded from fitting and solo testing.
From 1,641 solo events, 541 were on those uploaders and one lacked enough
lead time. The remaining 1,099 split by uploader hash into 553 training
events (98 groups) and 546 evaluation events (97 groups).

| Test on the 546 solo events | Real time beats shifted time | 95% uploader bootstrap |
|---|---:|---:|
| Box area alone | 56.6% | 50.8–62.2% |
| Learned score, crop centered at the true midpoint | 69.0% | 63.7–74.1% |
| Same model, each comparison centered independently | **61.7%** | **55.9–67.3%** |

Use the last row. The [post-hoc audit](audit.py) redecoded the clips
with separate crops anchored at each candidate time. This removed an
advantage the original crops gave the real midpoint. The training
examples still have that bias. Each event contributes two comparisons
with half credit for ties. Average within uploader then across groups.
A shifted timestamp may itself contain another call.

## Caller results

316 events in 89 clips from 73 uploader groups had two eligible tracks.
Select the moment with the largest smaller bird from each group. The
73 primary pairs come first in the deck, with shuffled IDs and sides.
The remaining 243 are available for inspection. They repeat groups.

A single AI reviewer used muted seven-frame sheets and closer views of
selected cases. The [answers](visual_pilot.json) were saved before reading
the predictions. One likely visible caller could be picked in **20/73**
(10 A, 10 B). Of the rest, 33 were unclear, 14 showed neither, 3 showed
both and 3 were invalid, including an apparent repost. Some clips show
feeding or two birds touching bills. Manual screening cannot exclude all
reposts. There was no independent second reading or acoustic localization.

| Forced choice on those 20 | Agreed with visual pick |
|---|---:|
| Learned score | 11/20 |
| Larger bird | 9/20 |
| Local increase in box area | 9/20 |
| Mean of learned scores shifted ±400 ms | 10/20 |

The [pilot results](pilot_results.json) are agreement on a small selected
subset. The primary comparison against chance gives p = 0.824. Treat the
margin as a relative preference only. The ranker has no way to recognize
a third, off-screen caller, simultaneous calls, or a false audio detection.

## Use locally

The generated deck is at `data/experiments/0132-audiovisual-caller/blind/index.html`.
Open it in a browser, using the local file URL with `#second` appended
for the second reviewer. Each reviewer should use an independent browser
profile and avoid the answers, predictions and model output. The deck
uses local storage, with separate keys for the two sessions. Export the
answers after all 73 primary cards. Use independent reviewers, since
assigning two slots cannot establish their independence. The scorer rejects
incomplete primary sets, mismatched IDs, repeated answer files and the AI
pilot as a confirmation vote. An answer is A or B only with visible
bill opening or throat movement during the marked interval. Mark duplicates
or bad tracking Invalid.

From the repository root, with Python 3.10+, NumPy, SciPy, scikit-learn,
Pillow and FFmpeg installed, the following commands use the existing local
outputs. Replace the paths to the two exports when available.

```sh
exp=experiments/0132-audiovisual-caller
/usr/bin/python3 "$exp/test_caller.py"
/usr/bin/python3 "$exp/score.py" "$exp/visual_pilot.json"
/usr/bin/python3 "$exp/score.py" first.json second.json
```

For an individual call use `identify.py KEY START END` with the opaque
0129 key and audio times in seconds. It requires the 0129 index, cached
prompt vectors, manifest and original video. Supply a low-crowd call.
The single-call command takes its timing from the caller and skips the
batch audio filter. It loads the frozen [weights](model.json), reports
the two normalized midpoint boxes and their relative ranking, and abstains
when two suitable tracks cannot be found.

```sh
/usr/bin/python3 experiments/0132-audiovisual-caller/identify.py 3ec015d9b7 9.3388 9.5982
```

To regenerate from the 0126 and 0129 caches and local videos, run in order.
Allow about 5 GB for intermediate crops and the review deck. After building,
the deck, scorer and single-call command work without the intermediate
`crops/` directory. Rebuild with prepare.py before rerunning training or
rendering. All generated files stay under the local data tree.

```sh
export OPENBLAS_NUM_THREADS=1
exp=experiments/0132-audiovisual-caller
/usr/bin/python3 "$exp/prepare.py" --jobs 8
/usr/bin/python3 "$exp/run.py"
/usr/bin/python3 "$exp/audit.py"
/usr/bin/python3 "$exp/review.py"
```

The original deck version is `565fc669aa779662`. The batch predictions
have SHA-256 `93a7bc22fcd6f92d6301ccdb540bfe5d34facd0ab3898d8f289d3547f194bd9f`.
The pilot answers have SHA-256
`3707de3cc28e5fffd30ef7b828d5857ac608d6dd11e0d442dc6db1921c86e927`.

## What changed

Keep caller attribution out of production and out of training labels.
Prioritize shots with two separated, side-on bills visible throughout the
call. Collect blind agreement on those before training another ranker.
A follow-up should center each shifted crop independently during training
and track bill opening directly. Use fresh uploader groups for that test.
