# Selection and reading instructions

Written before rendering or reviewing any of the paired moments.
Freeze the output of search.py. A separate uploader set is available
for the gesture score. Take it from the remaining candidates after
the primary sample, so do not use this for comparing the models.

## Match within a recording

Use a 450 ms patch every half second. Correct the clock for the
reported start offset. Exclude clock discrepancies over 100 ms and
duration differences over 250 ms. Require a center at least 1.55 s
from the start, 1.6 s from the end and a level above −75 dB. At
least three of five nearby 5 Hz frames must have two bird detections
above .4 confidence with intersection over union below .60.
Their respective square roots of frame area must reach .11 and
.065. Use the biggest and biggest suitable second detection.

Keep pairs at least 5 seconds apart, within 1 dB, and with median
sizes on the five frames within factors 1.5 and 1.75 for larger
and smaller respectively. Find the pair maximizing the higher
score plus a quarter of the score gap. Rank clips the same way,
take one per uploader, screening the two nearest scene embeddings
against one another, against all scenes of 0238 and 0241, and
against both selected scenes of accepted pairs. Skip similarities
above .993. This compares selected frames, so some copies can remain.

From 3,082 videos the filters gave 174,740 pairs in 386 clips from
320 uploader groups. Keep the first 150 eligible uploader groups
for the reviewed score, then 80 others for the unrestricted 0243
gesture score. A high rank in this pool can mean a low absolute
score. These are selected contrasts only.

## Blind read

Shuffle the 460 moments together with seed 244. No file ID, caption,
paired side, model identity or score is displayed. Read 9 silent
cropped frames every 250 ms. Score an action present at any of the
**central five** frames, marked in gold, using the outer frames for
context. A reader may remember a similar bird or see embedded text.
Record further inspection before looking at the key.

* D as in 0238, clear crow-like bird on a support directing a display
  at another bird. Drooped trembling wings or repeated wing flutter
  plus gape or reaching. Repeated upward gapes with a clear bill
  insertion also qualify. Exclude fighting, flight and landing.
* P plausible with weaker evidence, uncertain target, bent posture
  reaching with an open gape, ambiguous wing movements or a single
  apparent transfer.
* H human-directed or nestling. C other visible behavior.
  X too small, obscured, edits, clearly other species or outside
  scope. Keep visible hard negatives in C where possible.
* Additional evidence flags independent of class. B at least two
  crow-like birds visible, G clearly open bill, W droop, crouch or
  wing quiver on a support, T apparent bill contact. Do not score
  flight, takeoff, bathing, balance or landing as W. Manipulation
  of an object can count for G if the open bill is visible.

Commit to one primary endpoint. D more frequent on the higher
reviewed score side in the 150 pairs. Test one-sided exact binomial
on discordant pairs, p < .05. Count absent evidence including X as
zero on both sides. Report a sensitivity excluding pairs with either
side X. D or P, B, G, W, T and the other 80 pairs are descriptive.
No pair-level decisions after reveal. One AI reader only.
