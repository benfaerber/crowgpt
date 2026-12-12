# 0129 — Can every clip in the video corpus be indexed once, so a new question is a query?

> **Protocol written 2026-12-09, before any detection was compared with a label.**
> Everything under "Declared first" was fixed then. Anything else is marked **exploratory**.

## Question

Experiments 0123 and 0126–0128 each rendered 100–160 contact sheets from the
local video corpus, coded them blind for one question, and lost most of the
sample to gating: 22 verified arrivals, 5 raptor transitions, 3 take-offs with
calls on both sides. The corpus holds 5,550 clips and 87.5 hours. Most of it
has never been looked at.

Can one automatic pass over all of it — detections, tracks, camera motion and
image embeddings, stored per clip — reproduce what those blind coders wrote
down well enough that the next hypothesis starts from a query instead of a
sitting?

## Declared first

### What is built

- `corpus.py` lists every clip under the folders it is given and hashes keys
  and uploaders.
- `index.py` reads each clip at 5 frames a second (longest side 960 px, at most
  20 minutes) and stores every detection above 0.25, the camera's shift from
  the previous frame by phase correlation, and once a second a CLIP ViT-L/14
  embedding of the whole frame plus CLIP and BioCLIP 2 embeddings of up to
  eight detected animals. Nothing is decided at this stage.
- `tracks.py` joins detections into tracks after undoing the camera shift.
- `readings.py` turns tracks and embeddings into the readings below.
  Embeddings are read zero-shot against text; no classifier is trained on the
  labels.

### The test set already exists

`labels.py` joins the blind labels of 0123, 0126, 0127 and 0128 to the corpus:
415 clips, 544 sittings. (0104 kept five frames a clip and no video, so it
cannot be joined.) Those labels were coded from 16-frame sheets, blind to
audio. No new labelling is done here.

### Split

Uploaders are split in two by the parity of their hash. The **development**
half chooses the detector and every threshold. The **held-out** half is scored
**once**, after `readings.py` is frozen. Only sittings marked clean count.

### Detector

RT-DETRv2 (COCO classes) against OmDet-Turbo (asked for bird, crow, hawk, owl,
eagle, person, dog, cat, squirrel), both on the development clips. The one
with the higher three-bin accuracy on *crows in view* runs the corpus; a tie
within two points goes to RT-DETRv2, which is nearly twice as fast.

### Readings and their bars (held-out half)

Each is scored over the seconds the coder was shown: 4 s before the marked
call to 14 s after for 0126–0128, the first 300 s for 0123.

| # | Reading | Label | From | Bar |
|---|---|---|---|---|
| R1 | Crows in view: none, one, several | `corvus_visible_at_call` (0126), `corvus_count` (0127, 0128) | tracks | three-bin accuracy ≥ 0.70 **and** none-versus-any AUC ≥ 0.85 |
| R2 | Distance | `scene_distance` close vs. far (0127) | box size | AUC ≥ 0.80 |
| R3 | Caller flying or perched | `caller_locomotion` flying vs. perched (0128) | track speed and crop embeddings | AUC ≥ 0.80 |
| R4 | Camera pan | `camera_pan_artifact` (0126) | camera shift | AUC ≥ 0.75 |
| R5 | Raptor in view | `predator_state` perched, mixed or on the ground vs. absent (0123, fixed cameras) | crop embeddings | AUC ≥ 0.80 |
| R6 | Food in view | `food_visible` feeding or offered vs. none (0127) | frame and crop embeddings | AUC ≥ 0.75 |
| R7 | Sky behind the bird | `sky_background` (0128) | frame embeddings | AUC ≥ 0.80 |
| R8 | A bird arrives after the call | `post_event` arrival vs. stationary (0126) | change in tracks | AUC ≥ 0.70 |

AUCs carry a 1,000-draw bootstrap interval resampled by uploader. A reading
with fewer than 10 held-out clips in its smaller class is reported as
underpowered whatever it scores.

**What a pass means:** the reading may be used to *select* clips for a later
experiment. It does not mean the reading may stand in for a blind label in a
confirmatory test; that needs the later experiment's own check.

**What a fail means:** the reading is not offered, and the README says which
layer let it down.

## Results (2026-12-10)

Everything above this line was written before a detection was compared with a
label and has not been edited.

### The pass

5,550 clips, 87.5 hours, 1.57 million frames, none unreadable, 4.2 hours on
the one GPU. The index is 2.5 GB under `data/experiments/0129-dense-video-index/index/`,
one file a clip.

### Detector (development half, 252 sittings)

| Detector | Best three-bin accuracy | Speed |
|---|---|---|
| RT-DETRv2, COCO classes | **0.829** | 155 frames/s |
| OmDet-Turbo, animals by name | 0.786 | 84 frames/s |

RT-DETRv2 ran the corpus. The count settings that came with it — detections
above 0.6, tracks of at least three, the 90th percentile of birds in shot over
the window — are the best of 144 combinations tried on the development half,
so the development figure is optimistic by construction. The held-out one
below is not.

### Readings (held-out half, scored once)

| # | Reading | n (pos / neg) | Result | 95% interval | Bar | Verdict |
|---|---|---|---|---|---|---|
| R1 | Crows in view, three bins | 174 | accuracy **0.868** | — | 0.70 | pass |
| R1 | Any crow in view (0126) | 52 / 3 | AUC 0.792 | 0.36–1.00 | 0.85 | underpowered |
| R1 | Any crow in view (0127) | 55 / 6 | AUC 0.991 | 0.97–1.00 | 0.85 | underpowered |
| R1 | Any crow in view (0128) | 52 / 6 | AUC 0.931 | 0.85–0.99 | 0.85 | underpowered |
| R2 | Close vs. far | 25 / 18 | AUC **0.967** | 0.88–1.00 | 0.80 | pass |
| R3 | Flying vs. perched | 8 / 39 | AUC 0.978 | 0.92–1.00 | 0.80 | underpowered |
| R4 | Camera pan | 13 / 42 | AUC **0.821** | 0.69–0.93 | 0.75 | pass |
| R5 | Raptor in view (fixed cameras) | 39 / 11 | AUC **0.916** | 0.73–1.00 | 0.80 | pass |
| R6 | Food in view | 25 / 36 | AUC **0.873** | 0.78–0.95 | 0.75 | pass |
| R7 | Sky behind the bird | 11 / 47 | AUC **0.944** | 0.87–0.99 | 0.80 | pass |
| R8 | Arrival after the call | 5 / 36 | AUC 0.956 | 0.87–1.00 | 0.70 | underpowered |

Six pass, three are underpowered by the rule declared first, none fail. R1 was
declared as two conditions: the three-bin call passes and the none-versus-any
half cannot be judged, because the earlier experiments gated on audible crows
and so almost every sheet shows one.

The three-bin table (rows are what the coder wrote, columns what the index
called):

| | called 0 | called 1 | called 2+ |
|---|---|---|---|
| **0** (15) | 9 | 0 | 6 |
| **1** (76) | 2 | 63 | 11 |
| **2+** (83) | 2 | 2 | 79 |

### What to hold against these numbers

- **The index counts birds, not crows.** Six of fifteen clips with no crow in
  view were called "several": the detector's class is `bird`. A pigeon flock
  reads as a crowd. The species of a tracked bird is in the BioCLIP crop
  embeddings and nothing here uses it for the count yet.
- **The count errs upward.** Eleven single-crow clips were called several and
  two the other way. A track that breaks and restarts is two birds for a
  moment, and the 90th percentile keeps that moment.
- **The test clips were not drawn at random.** 0126 picked its sheets with a
  bird detector's own arrival signal and 0128 with a motion signal, so R3 and
  R8 are scored on clips an earlier detector already found easy. Their true
  rates on unselected clips are lower by an unknown amount.
- **The coders saw sixteen frames; the index saw every fifth of a second.**
  Some disagreement is the index seeing a bird between two frames of the
  sheet. Nobody has checked which side is right on the disagreements.
- **Which raptor** (exploratory): 33 of 39 held-out fixed-camera clips named
  the right group, but 3 of 4 hawks were called eagles. Too few hawks to say
  more.
- These are public clips. Crow species is unverified, and none of this is
  about the kept captures.

### What the index holds (exploratory)

`survey.py` counts candidates across all 5,550 clips. None of these events has
been looked at by anyone; the counts say how many there are to check, not how
many are real.

| Candidate | Clips | Uploaders |
|---|---|---|
| A bird tracked somewhere in the clip | 5,279 | 2,587 |
| Never more than one bird in shot | 2,057 | 1,237 |
| Steady camera, no cut | 2,032 | 1,130 |
| A tracked bird takes off, 3 s of clip either side | 1,163 | 626 |
| … on a steady camera | 479 | 263 |
| A tracked bird lands, 3 s either side | 1,141 | 623 |
| A bird enters shot mid-clip | 3,480 | 1,802 |
| … on a steady camera | 1,195 | 675 |
| A raptor read in shot (share ≥ 0.9) | 440 | 274 |
| A raptor appears after 5 s without one | 58 | 51 |
| Food read in shot (share ≥ 0.9) | 1,985 | 1,026 |

Two thresholds moved after the labels were seen, and the script says so. At
0.5 the raptor reading fired on 12–28% of ordinary crow clips — a crow's crop
takes some hawk and eagle mass — and the survey first reported 1,243 raptor
clips. At 0.9 it fires on about 2% and keeps 85% of the fixed-camera raptors.
Food at 0.9 is right about six times in ten on 0127's labels: it ranks clips
well (R6) and selects them badly.

"A bird enters shot" is in 63% of clips, which is 0126's filming bias again —
people keep rolling as birds join — plus every track that broke and restarted.
It is not a count of arrivals.

### Correction, 2026-12-11: the take-off and landing counts are not real

0130 rendered contact sheets for 109 of the take-off candidates and 100 of
the landing candidates and had each coded blind, twice. Seven of the 109 and
eight of the 100 were the event the index named; on most of the rest the bird
stayed put and the crop reading had flickered, or the track had jumped to a
neighbouring bird. Moments the index read nothing at held an event 8% of the
time. Read the take-off and landing rows of the survey as an upper bound an
order of magnitude too high, and treat the arrival and raptor-entry rows as
unchecked in the same way.

## What it changed

1. **The next video experiment starts from a query, not a sitting.** 0128 had
   3 take-offs with calls on both sides; the index offers 479 steady-camera
   candidates from 263 uploaders. The first use of any of these lists is to
   render sheets for a sample of about 50 and measure how many are real —
   the readings were validated per window, the events were not validated at
   all.
2. **Four readings are usable for selecting clips**: distance, camera pan, sky
   behind the bird, and raptor in view at 0.9. The three-bin count is usable
   once it is restricted to birds whose crop reads as a corvid; as it stands
   it would carry pigeons into a crowd covariate. Flying-versus-perched and
   arrival look strong and are underpowered; treat them as unproven.
3. **Food is a ranking, not a filter.** Do not build a "feeding" subset from it
   without looking.
4. **The open-vocabulary detector was not worth it.** Asking for crows, hawks
   and owls by name was slower and counted worse than a plain `bird` box with
   the species read from the crop afterwards.
5. **Not built, and still the most valuable piece:** which visible bird is
   calling. The tracks are the input it needs; the audio side (caw onsets per
   clip) already exists from 0126.

A new question about what is in the frames is now a function in `readings.py`
or a phrase in `prompts.py`, answered from 2.5 GB of arrays in under a minute.
A question about a class the detector never boxed — a squirrel, a hand — needs
the pass re-run.
