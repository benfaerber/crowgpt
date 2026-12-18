# 0356 · From a recording to a social graph

Can we recover links directly from continuous, unsegmented audio with
a library of known voices from other dates? Use the same local 24
multichannel files on 18 dates as 0343. The 14 recordings without
local audio remain outside this test. Freeze the list. Count all
false positives, including in otherwise empty time.

This is model development on previously studied birds. We know aggregate
call counts and social results from 0340 through 0355. No claim of an
independent biological sample. Require the following separation.

* Blind detection. No labels including times or caller at inference.
  Four folds by calendar date, sorted within each colony and assigned
  cyclically. A small temporal convolutional model processes 20 ms
  frames, with a relative spectrum and a recording-specific noise floor.
  Train on other folds in both colonies to separate named calls from
  song, uncertain/group calls and background, with auxiliary start and
  end estimates. Use no identities, partners or location labels as
  features. Use the same training recipe in all folds.
* Build non-overlapping proposals before checking against the truth.
  Named posterior smoothed over three frames, threshold .38, require
  peak .56, split using internal start evidence. Length 80–2,000 ms.
  Exact implementation frozen in code before checking. Match predictions
  one to one, smallest onset error first, to named non-song reference
  events within 100 ms and temporal intersection at least one quarter
  of the union. Report precision, recall, F1 and gross error sources.
  No dropping hard files or choruses to improve precision.
* Enrol voices as in 0343, same colony but on other dates, with a
  one-second isolation requirement. No use of the target date's names
  or boundaries. Also score the broader 50 ms enrolment and level-only
  and duration-only alternatives. Use the roster supplied by the study.
* As in 0350, check predicted caller changes using the other colony's
  labelled examples with threshold .5. Primary graph uses these filtered
  changes within one second, normalized by **all** detected counts.
  Compare to the graph without filtering. Report the fraction of accepted
  combinations that are genuine changes and the fraction getting **both
  names** right. Also count switches actually captured between mates.
* Compare a mate to a rival of the mate's sex as in 0340. A useful lead
  needs a pooled score of at least .7, p <= .05 in 99,999 random
  sex-preserving assignment shuffles and better than .5 in each colony.
  Show unique first place among all, deleting each date in turn, scores
  for correctly recovered links alone, and scores for the rest. A high
  rank with mostly erroneous links is insufficient evidence of detection
  of social exchanges. No presenting a ranked graph as a literal
  identification of an individual caller, addressee or call meaning.

Any refinement after the scores will be marked as such. No test-day
labels may tune thresholds or train the blind predictions.
