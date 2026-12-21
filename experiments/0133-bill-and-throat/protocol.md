# 0133 · Can bill opening and throat movement locate a caw?

Plan saved after inventory, before scoring. This is a feasibility study.
Use the 73 human judgments from 0132 for development, including 46 A/B
answers. Never fit or select settings on the new uploader groups.

* Combine 0126 and 0130 caw times. Exclude all 268 uploader groups in the
  0132 event list, keep 100–600 ms whole caws, and require one or two
  tracked birds with mean corvid score ≥ 0.5 and a box at least 38 pixels
  on its shorter side. To increase yield require five consecutive detections
  centered on the call, not nine. Rank by the smaller bird's short side
  multiplied by (1 − 0.3 × crowd score). Take one pair per uploader (46);
  take one solo per remaining uploader (104). This does not guarantee
  different individual birds or eliminate cross-posts.
* Measure separation of dark upper and lower bill edges with a lighter
  gap in side view. Estimate movement under the bill relative to the
  head. Assess the individual measures and a combined ranking. Freeze
  the method after development, before computing held-out results.
* Primary timing test on solo birds. Compare the combined score at the
  call with its mean at −320 and +320 ms, using the same support and
  the local box at each time. Count ties separately. Require at least 30
  non-ties, more wins than losses and two-sided exact sign p < .05.
  Report individual features, coverage and failures. A solo bird can
  still be a bystander. This endpoint tests timing only.
* Caller test on the 46 fresh pairs. Hide rankings, show muted videos
  with the audio interval marked. Report agreement on single A/B labels
  and compare with a larger-bird baseline, a time-shifted score and the
  frozen 0132 ranker. Report abstentions as misses in the full denominator.
  Single-reviewer results are exploratory. Confirmation requires two
  independent reviewers agreeing on at least 30 A/B cases, above chance
  (two-sided exact binomial p < .05) and better than all three controls.
  Exclude duplicates and invalid clips by reviewer labels before scoring.

## Frozen after development

Use the sum of normalized gap evidence and positive excess motion in
the throat patch over the crown patch. Average seven 25 Hz samples about
each tested time. Missing or low-quality evidence contributes zero.
For timing use a two-sided sign test ignoring differences within 1e-9.
Side analyses of the individual features and the head detector score
are descriptive. Also describe correlation with crow-band RMS in dB
against a ±320 ms shifted envelope over the central 25 frames.
Compare to 0132 on common eligible clips only. Its nine-frame requirement
can exclude clips accepted here. Use C001–C073 development annotations
for training the profile detector only. No fresh answers enter the model.
