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
