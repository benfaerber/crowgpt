# 0351 · Can previous days' timing predict the next caller?

The social ranking in 0340 pools the very calls used to make the
prediction. Switch to a different task. Can the sound log on days
already over tell which bird will come in next today?

Use the same 2020 and 2022 rosters, with no sex, mate, acoustic
or situational features. For each named non-song call, consider only
the immediately following label. A test case is a different named
caller beginning 0 to 500 ms after the first ends. Unknowns, song
and chorus are barriers. The decision time is the end of the first
label, with the fact of a quick change given. Also report the fraction
of calls that even yield this opportunity. Use all alternatives
except the focal caller. No guarantee the candidates are present.

On each day after the first, use cumulative data from earlier calendar
dates. First-second score from 0340, without mate labels. Compare to
past candidate call count, normalized 2–12 s score, calls in this file
before the focal offset, and exponentially weighted recent calls
(tau = 10 s). Show per-event and per-day top-choice accuracy splitting
ties equally. Primary is mean by test day, pooling days with switches.
Compare the first-second score against each baseline. Resample whole
dates within colony with predictions fixed. Also report each colony,
first or second half of dates, and success with both birds known
to have called on earlier days. Later days and earlier days share
birds and history. Quantify failure when focusing on mates only.

A stronger comparison tests what timing adds to observed activity.
Use a choice model estimating one coefficient per input. Learn on
the other colony only. Baseline inputs are recent activity at 1, 10
and 60 s, recency of last call, number of earlier calls in this file,
number in earlier days and the 2–12 s score. Add the first-second
score. Use log(1+x) for counts, cap recency at 300 s, scale the
coincidence inputs to log(1+100x) and log(1+10x) for short and long,
respectively. Ridge penalty 0.01 on the mean natural log loss,
after training-set scaling. No tuning. Score held-out gain in bits
and top accuracy, using day weighting. Separate 0.5–2 s switches as
a slower comparison. No causal inference.

Checks include exclusion of preceding overlap, one switch per burst,
the absence of any recent call from either participant, and the
performance of the same forecast when earlier-day close edges are
relabeled among birds. This is a new prediction task in known data.
If the only gain occurs after looking up the real partners, it fails.
