# Count forecast plan, before new features or predictions

Follow up 0141 and 0145 on the same recordings. The association of first
interval with length is already known. This is internal testing, with no
external registration. Freeze the original 0138 American Crow recordist
halves. No fitting on the second half, named Hooded Crows, additional audio
or video. Clip selection, segmentation and count are retrospective. Do
not use the archive category labels as targets. Restrict to runs of at
least two detected events. The raw sample window starts at the segmented
event boundary. It must end before the next event. No silence after the
last input event, filename, position in the file, or clip length as features.

Test four forecasts on equal-recordist weighted data.
1. Total count (2, 3, 4, 5, 6+) using the first 100 ms.
2. Same with the whole first caw.
3. After two complete caws, distinguish exactly 3 from 4+.
4. After three complete caws, distinguish exactly 4 from 5+.

The two binary tests deliberately require at least one more call for
both groups, so merely detecting a final caw cannot solve them. Also
report ordinary inclusive forecasts (2–3 vs 4+, 3–4 vs 5+), top class
accuracy, and exact 2–5 counts. Train standardized logistic regressions
C=.1 with equal total training weight per recordist. Use improvement in
bits of log loss against training proportions, bootstrap intervals and
two-sided sign randomization over recordists, Holm over the four tests.
Inspect balanced accuracy or AUC, within-file ordering of different lengths
and recordist-matched negative controls. Ablate cadence, shape, received
level and a preceding background patch. For binary predictions, test
incremental value beyond pace. Repeat on reserved names in recovered
American Crow audio and on mixed video soundtracks.

Separate benchmark on 0139. Average unequal-length comparisons within
bird, date, location and recorder model, then weight each bird equally.
Use counts 2–5. Show simple first-interval direction, number of birds,
leave the two most frequent birds out and acknowledge dependence. The
prior inventory found 62 groups from eight birds. No assumption that these
are 62 independent animals. Compare first-caw and equal-prefix model
predictions too. Test a separate pulse definition with no whole-run quality
gate to expose endpoint selection effects.
