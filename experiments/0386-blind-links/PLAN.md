# 0386 · Combine independent tracks with call-level evidence

0385 is training. This plan precedes evaluation of those tracks and
any additional audio. The earlier continuous model picked a mate
first for 7/16 birds. Using only the strongest assignment for each
event raised that to 9. Its errors alone accounted for six first
choices. A useful improvement must also recover real events.

## Frozen procedure

1. Keep the blind detections and full candidate list from 0374.
   Add the maxima of the new onset evidence near each proposal,
   always with the rule fixed in advance. For items with exact
   estimated starts of separate calls, inspect 100 ms on either
   side. For an overlap, use its entire interval and 100 ms extra
   on either side. Compare the candidate's support to rivals,
   consider joint support for both names and alternatives with
   names swapped. No identity-specific weights, sex, frequencies,
   historical graph, social labels or test-time observer marks.
2. Primary augmentation uses the independent random-voice tracks
   from 0385. Fit on the *other* colony's development examples,
   with the same gradient boosting settings as 0374. Keep strict
   timed assignment targets for supervision, not social links.
   Apply to the test colony. Use both colonies in the two directions.
   Drop all but the strongest assignment per event after the 0374
   normalization. Keep its probability as the weight. Estimate
   relationships by the summed link weights divided by the geometric
   mean of estimated participant counts. Leave ties as misses.
3. Secondary checks retain all assignments, add both sets of tracks,
   and restrict to the two branches separately. Compare using
   only correct assignments and only errors, holding the full
   denominator fixed, as in 0374. The earlier models generating
   the opposite colony's development predictors may have used the
   focal day in training. On additional dates none of that audio
   was available for the fits.

## Evaluation

- Primary **event** outcome is the 0385 paired search with an
  allowance of 5 per recording hour, ranked within each colony,
  credit for both exact names and earlier start within 150 ms
  of an unmatched event. Use the common 250 ms suppression.
  Compare to 0374, targeting at least 60%, a positive gain with
  lower bound above zero in a fixed-prediction day bootstrap, and
  no loss in either colony. Show average precision and results at
  1, 10 and 20 per hour, with the same denominators.
- Primary **relationship** outcome is a mate ranked first from
  continuous recordings. Compare to 0374's full model *and* its
  strongest-only variant. Seek 10/16 firsts, both colonies better
  than the original 0356, p ≤ .05 against 99,999 shuffled partner
  networks preserving sex, colony and triads, and fewer firsts from
  errors alone than correct assignments alone. Report both
  within-sex ranking and all-candidate concordance with observer
  labels, date intervals and deleting each date. These measures
  cannot validate exchange detection in isolation.
- Require the corresponding gain to repeat over the previous
  listener on 0358 for a claim of repeated improvement. For links
  compare strongest to strongest and also show the original 0374
  comparison. Preserve every miss. With ten dates the uncertainty
  will be large, particularly for relationships that the named
  birds did not exhibit during that period.
