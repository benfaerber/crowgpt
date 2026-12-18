# 0357 · Which automatically detected changes can we trust?

The continuous test in 0356 had 201 correctly named changes among
1,599 candidates. We saw that broader voice enrolment raised voice
accuracy. This follow-up is development on the same 24 recordings.
We will use the resulting fixed rule on a separate cache of previously
unheard dates in 0358. No choice here may use that audio. The labels
on those dates are already part of the biological analyses.

Use **all** 0356 detector intervals. Average probabilities from broad
and isolated enrolment with weights 2/3 and 1/3, then take each best
identity. For each pair of different guesses starting within a second,
learn a reliability score for **both names correct** under the same
strict event match as 0356. Use a shallow histogram gradient booster.
Inputs comprise individual detector confidence, internal timing and
boundary posteriors, widths and margins to other events, relative level
and spatial changes, spectral and embedding differences, within-event
voice certainty and agreement between the two enrolment strategies,
posterior overlap, and the 0350 change model. No time of day, named
bird features, comments, mate status or previous social graph.

Cross-validate this last step by whole date with a fixed seed. Base
model scores came from different partitions that may have used some
of the same dates to fit on other folds. Treat the estimates as
development only. Report precision and recall at fixed thresholds,
average precision, performance by colony and date and the same
numbers for annotated partner pairs. Compare the native .5 cutoff
with selecting the top tenth of candidates separately per date, and
the simpler score formed by multiplying the two detector confidences,
two voice confidences and the change probability. Don't use the
social rank to choose which to prefer. Report the number of true
changes lost through missing detections and wrong names.

The primary prospective rule is to keep candidates scoring at least
.5. Report uncertainty and density, even when no examples survive.
A lead for triage should have more than half its nominations right
and keep at least one in twenty real reference changes overall. This
standard is for reviewing short examples only, well below what's
needed to infer a communication graph reliably. Also report whether
one can deliver clips without triggering on a single bad recording.
