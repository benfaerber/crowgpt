# Does vocal information survive a level match?

Diagnostic observation on 0239 development. Feature 437 of 1024 (zero
based) has standard deviation 0.000073 in 0237 training. On quieter
footage it can exceed its mean by over 10,000 such deviations. It can
contribute more to the predictions than all the other features together.
Check its contribution to both 0239 and 0240 and show the results after
removing it from the fitted logit. Retain the original test unchanged.

## A transfer test on human labels

Extract the strongest 450 ms in each hand-reviewed one-second interval
of the American Crow corpus with available audio, next to the 0237
pipeline. Use candidate starts at 0 to 550 ms, step 50 ms. Exclude the
marked series and all recordings that trained 0110. Audit any overlap by
source and reference. Use the American Crow files in the catalog only.
Do not treat missing labels as negatives. Retain reviewed no-crow
intervals separately. Check both 0239 scores on these examples, a
version of 0237 with unit-length embeddings instead of standardization,
and the same approach after adding adult examples as negatives.
Primary descriptive contrast is *within* files with both begging and
other calls, use a recording then recordist as averaging units. Look
at the raw performance and at level-matched comparisons. Examine
performance in the winter and on the Hooded Crow cases.

## Does a better acoustic classifier transfer?

Develop only on 0238 and previously labeled audio. Fit a unit-vector
logistic model to the reviewed American Crow examples with other call
types and explicit no-crow examples as negatives. Check whether it
works outside those circumstances, on marked individuals and on the
0238 video. Compare to learning directly from the silent display
intervals. Use earlier videos as development only. Before joining any
new 0241 audio, choose one model or combination and write it down. Test
whether its mean score is higher during D displays of the unseen 0241
uploaders than in the same clips' inactive periods, using only pairs
within 1 dB in 500–4500 Hz. Keep four distinct windows per class
or more per clip as in 0239. Use a one-sided uploader sign-flip test
and report uploader-weighted ranks, a bootstrap interval, individual
signs and the matched level baseline. Also test the original 0239
hypotheses separately as a replication. Do not pool development
and test silently. A positive classification result could reflect
generic vocal activity. Require separate checks on other calls.
