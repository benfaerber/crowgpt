# 0132 · Which visible bird called?

Written before fitting or reviewing any pair. The 0126 audio segmentation and
0129 tracks already showed a mean increase in apparent box area at the
midpoint of a segmented caw in single-bird shots. Those shots are development
material. The unit we want to predict is the visible track at that moment,
without inferring individual identity across clips.

1. Rebuild the pilot inventory. Retain 100–600 ms calls at least 60 ms from
   either edge of a crow window with P(several) below 0.583. Require one or
   two continuous tracks over nine 5 Hz frames, each with mean corvid score
   at least 0.5, median square root of normalized area at least 0.08 and
   clear of the image edges. Exclude **every** two-bird uploader from fitting.
2. Learn a ranking from single-track clips. Compare the true call midpoint
   with ±0.4 s offsets in the same shot using local changes in box geometry
   and pixels. Use a regularized linear ranker. Check timing on unseen solo
   uploader groups. These are noisy proxy labels, not confirmed callers.
3. In two-bird footage rank A vs B using the same model, with size alone,
   local box area change and shifted model scores as controls. Preserve
   ties and report coverage at a fixed greater-than-zero margin. A ranking
   always assumes that one of the two called. Do not display probabilities.
4. Review muted, randomly ordered, side-randomized pairs blind to predictions.
   First pass uses one event per uploader with the largest smaller bird.
   Label A/B only with a convincing timed bill opening or throat movement
   and no comparable movement by the other bird. Both, neither, unclear
   and invalid are distinct. Exclude duplicate footage. A single AI reading
   is exploratory. Confirmation requires two independent reviewers agreeing
   on one visible caller, at least 30 distinct eligible uploader groups,
   above 50% by a two-sided exact binomial test (p < .05) on one event per
   group, and better accuracy than size and shifted controls. Never infer
   that a silent-looking bird is silent. An off-screen caller is possible.
