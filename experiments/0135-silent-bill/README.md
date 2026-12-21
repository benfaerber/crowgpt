# 0135 · Can silent video predict when a caw starts and ends?

**Only occasionally.** The automatic detector matched both audio boundaries
within 120 ms in **9 of 75 clips**. Randomized timing produced 3.76 matches
on average. That exceeds the timing baseline but falls far short of the
planned minimum of 38 clips. Only one match came from the 18 previously
unused recordings.

![Audio and two measures of bill opening aligned to the caw midpoint](alignment.png)

## What was hidden

The [plan](protocol.md) specified the scoring rule after still-image
screening and before sequence annotation. We searched existing 0126 and
0130 audio detections, filtered to whole 100–600 ms calls with one
tracked corvid-like bird at the midpoint, and preferred larger views.
The initial search found 88 unused recordings in 55 uploader groups.
We kept one candidate per group, supplemented by 171 single-bird clips
from 0132 in other groups. These older solo clips are separate from
the two-bird human reviews.

For each of the 226 clips, we decoded 51 frames at 25 Hz and held the
crop fixed. The audio midpoint was hidden at a random frame from 15 to
35 inclusive. A still 440 ms to either side of the midpoint was used
to screen for visible bills, favoring profiles and skipping recognizable
reposts. The [75 selected views](profiles.txt) include 18 previously
unused recordings and 57 earlier solo clips. Only three of the 75 come
from uploader groups absent from the earlier studies. No two selected
clips exceeded .95 thumbnail correlation in the repeat check (maximum
.743). Edited copies or the same bird can still recur.

One AI reviewer marked all visible openings on muted strips without
seeing the timing key, detector scores or waveform. The rough bill points
selected for the strips only control the display. The locked [reference
marks](reference.txt) give the clip number and inclusive, zero-based frame
ranges. A dash means no visible gap, a question mark unreadable. The
reviewer marked 66 openings across 43 clips, 15 more clips had no visible
opening and 17 were unreadable. These are approximate visual observations
from small crops. They have no independent human verification.

The 0133 tracker finds the head automatically from the full 224 px
crop, with its classifier trained on earlier two-bird head annotations.
It looks for a lighter gap between two dark mandibles. A score of at
least .15 counts as open. Bridge a one-frame gap, then require two
samples or more. The detector uses the whole sequence offline. It sees
neither audio nor the reference marks. The initial selection and crop
were anchored to an audio detection, so this test assumes a short
candidate window and a bird already in view.

## Timing test

A hit requires the same visual interval to start and end within 120 ms
of the segmented audio call. This is a tolerance of three samples at
each boundary. All screened clips count. The randomization compares
each strip to a new uniform placement of the same call duration over
the 21 allowed centers. It retains multiple openings and their durations.

| Source | Hits | Expected by chance | Earlier by 320 ms | Later by 320 ms | One-sided p |
|---|---:|---:|---:|---:|---:|
| Silent AI review | 11/75 | 4.19 | 0 | 1 | .00095 |
| Automatic detector | 9/75 | 3.76 | 0 | 0 | .00472 |

Both passed the timing test at .025 per comparison (99,999 randomizations).
Only **three clips** were hits under both readings. The p-values are
conditional on the chosen window, the random-placement model and this
sample. Anchoring the crop and screening a flank relative to audio can
affect the comparison. The sound times are segmenter estimates and a
lone visible bird can be silent while a different bird calls.

| Subset | Silent AI review | Automatic | Automatic null expectation | Automatic p |
|---|---:|---:|---:|---:|
| Previously unused recordings | 2/18 | 1/18 | 0.29 | .269 |
| Earlier single-bird recordings | 9/57 | 8/57 | 3.48 | .0097 |

Among the 36 clips with any automatic opening, the median absolute errors
were 130 ms for onset and 163 ms for offset. This is an optimistic
diagnostic. It selects the nearest interval using the sound time and
omits clips without a prediction. See [results.json](results.json).

## Can it recognize an open bill?

Across the 58 readable strips, the detector flagged 429 frames. The
silent reviewer marked 345 of those as open. It found **80% precision
and 43% recall** against the review (frame F1 .561). This pools frames,
so long events contribute more. At the event level only 22 of 50
predictions matched one of 66 reference intervals within the tolerance
(44% precision, 33% recall). Three of 15 strips with no visible opening
had a false alert. Portions of a strip can be obscured even if some
frames are readable.

The [follow-up check](audit.json) looked at a simpler target. At the
audio midpoint the detector flagged 18 open bills and the reviewer
marked 31. They overlapped on 16. The detector flagged only 7 at each
320 ms shift. On unused recordings alone it flagged 2 centrally versus
3 earlier and 1 later. This pattern needs independent replication.
The plot uses mean 700–4500 Hz audio level from the recordings and
counts open bills, with unreadable strips contributing no reference marks.

## Reproduce locally

Use Linux, FFmpeg, the local index and audio caches, and the existing
0133 development crops. The repo stores the ratings and aggregate
measurements. The clips, hidden key, traces and per-clip predictions
stay under the ignored data directory. The first six steps below reuse
the saved screen and annotations, so the local corpus must match.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=../../pipelines/representation/.venv-birdnet/bin/python
sha256sum -c frozen.sha256
/usr/bin/python3 cohort.py
/usr/bin/python3 samples.py
/usr/bin/python3 sheets.py
"$py" detect.py
/usr/bin/python3 run.py
/usr/bin/python3 audit.py
/usr/bin/python3 plot.py
"$py" -m unittest -v test_timing
```

For a new square video crop of a single bird, up to 10 seconds long,
run `"$py" predict.py crop.mp4`. The command ignores audio and emits
per-frame scores, open intervals and millisecond boundaries relative
to the beginning of the supplied clip. The 40 ms sampling interval
does not increase the source frame rate or correct audiovisual drift.

## What changed

Keep the detector for proposing short intervals for review. Its misses
rule out using it to assign callers automatically. The next useful check
is independent frame labeling on new, tightly framed side views, including
quiet periods and calls from outside the frame. That would establish
how often visible openings occur without a matching sound.
