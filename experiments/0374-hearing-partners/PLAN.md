# 0374 · Recover partners from recordings without marked times

0356 picked a known mate first for 5 of 16 partnered birds while
observers' separate onsets put a mate first for 13. Its errors also
had a strong social score. 0369 recovered some genuine two-bird
overlaps. Can we recover better timing networks by listening for both
kinds of evidence and keeping several competing name assignments?

The old scores, filenames, date totals, rosters, marks and relationships
are known. This is development. No new scores have been calculated.
We will lock the rules here, use the complete 0356 calendar, then use
the additional 0358 recordings once available. Both experiments use
the same known individuals and observer. No field trial.

## Fixed rule

1. Use **all audio**, 0356's unmarked detections and every pair of
   them within one second. Also use 0369's unmarked group detections.
   The base models exclude the whole date, or use the ensemble of all
   four for additional recordings. No boundaries, times or names from
   the test dates enter inference. Identification assumes a roster and
   labelled calls on development dates.
2. Pass each 0356 proposal through both frozen 0362 networks. For a
   single call, nominate the strongest three by the equal-weight
   average of (i) 0357's two-broad to one-strict voice classifier
   and (ii) the mean of the two neural network outputs after
   normalizing each to sum to one. Keep all distinct ordered choices
   between two detections. For groups, nominate all six unordered
   pairs among the mixed network's strongest four scores.
3. For each colony use **only the other colony's development data**
   to estimate the chance a nomination is correct. Fit three 0357
   boosters, one for single calls, one for close changes, one for
   two-name overlaps. Inputs describe detections, durations, voice
   scores, candidate ranks, agreement, and for changes, timing and
   evidence of different sources. No identity, sex, individual
   frequency, pair frequency, social status, time of day or date.
   No social label in training. The base detector on another
   colony's development dates may have been trained on the focal
   test day. This caveat does not apply to 0358's additional days.
4. Use 0356 matching to require a correct name and time, and on
   changes two correct names in order with matched onsets within
   one second. For groups require both names, span at most one
   second in the reference, and a unique match as in 0369.
   Renormalize per proposal only if the candidate probabilities
   sum above one. Sum resulting weights for each pair from both
   branches. Divide by the geometric mean of two estimated activity
   totals as in 0340, including both participations for a predicted
   group. Never use the true names to compute this score.

## Assessment

Primary endpoint is a mate first among all colony members for each
of the 16 partnered birds. A tied first place is a miss. Test by
99,999 random sex- and colony-preserving reassignments of the complete
partner graph, including triads. Seek at least **eight** first choices
on development, with at least one in each colony, one-sided p ≤ .05,
and better than 0356 in both colonies. Require a same-direction pooled
gain on the additional audio over 0356 before calling the improvement
repeated. Report all scores regardless of how many known links have
no opportunity on those dates. Resample whole dates within colony
20,000 times, recompute the ranking and differences, and leave out
one date at a time. Intervals refer to variation across dates with
fixed models, rosters and partners.

Check the ranking against alternatives of the mate's sex, and its
concordance with 0360's combined observer network among all candidates
of every bird. For the latter compare all pairs whose reference scores
differ, count predicted ties half and give each focal bird with any
comparison equal weight. Also report separate-call-only and group-only
scores, precision of proposed names, estimated positive mass that
corresponds to correct assignments, and rankings carried separately by
correct and wrong assignments with the full activity denominator.
The last split needs observer labels and is solely diagnostic. Compare
the single top-scoring assignment per event, including when the best
guess is weak. A good mate rank carried chiefly by incorrect names would
not establish reliable reconstruction.
