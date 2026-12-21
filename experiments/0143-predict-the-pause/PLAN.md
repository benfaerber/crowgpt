# Does the timing effect buy a usable prediction before the silence?

0138 and 0141 selected complete trains retrospectively. Their signals
suggest slowing before a pause. This is a follow-up on the same sources,
not a new untouched sample. Use the same recordist halves, train only on
the original American Crow development half and report all cohorts.

Compute a stream of candidate acoustic pulses solely from a past noise
estimate, recent low point and short sustained rise. Timestamp a decision
160 ms after the rise. Include third and later pulses after two intervals
of 0.30–1.10 s with reasonably similar received levels. Do not require
a future call, quiet tail, complete train or event quality after the decision.
Use an audio horizon only to avoid censoring at file ends. At the file
level these are already preselected species-positive recordings.

Primary endpoint is no further detected pulse by 1.30 s after onset.
Compare logistic probability forecasts with and without the most recent
inter-onset interval. Both get pulse ordinal, prior pace and level features.
Use paired mean reduction in log loss over recordists. Also ask if the
simple rule that a greater recent slowdown signals a pause ranks same-file,
same-ordinal pairs better than chance. Adjust two main p-values by Holm.
Check a longer horizon, a pace-relative window, a deliberately looser
future detector and transfer to recovered audio and video. Compare
the model with just the training base rate. Report absolute performance.
