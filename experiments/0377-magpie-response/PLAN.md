# 0377 · Does a longer chatter elicit a prompt response?

Published trials on territorial Eurasian magpies. The study reports a
difference in first-response latency **among trials with a response**,
especially between long calls and the slower short treatment. The
natural question for a listener is how much this changes the chance
of hearing a reply by a given time **including silence**. Compare the
long playback with the union of the short treatments first. Do not
claim the published result as a new finding.

We have seen the paper, trial counts and assignments, examples from
the first rows and the number responding. Trial files contain 77
retained trials on 17 dates. No cumulative response comparison or
adjusted test has been run. The variable key appears to describe the
wrong treatments. Use the paper's (a), (b), (c) order, with A as
long, B and C short. Counts independently identify A as the only
treatment with 25 retained trials and 18 replies, matching long.
B and C each have 26 trials and 20 replies. Leave B and C as codes
unless independently resolved. Do not use their latencies to
decide which is which.

## Primary comparison

For each trial take the recorded time to the first **any** chatter,
whether alone or overlapping. Silence means right censoring at
180 seconds. The first 60 seconds of observation coincide with
the playback. Define the outcome as 60 minus the time to first
response capped at 60. The effect, in seconds, is the difference
in mean time gained within the minute across all trials. Positive
means the clock spent more time past the first response. This
does not measure how long the bird continued calling.

Estimate the long versus short coefficient by least squares with
date fixed effects and square root of the starting distance to the
speaker. Contrast with the unadjusted mean difference. Use 19,999
random reassignments of long trials within date preserving counts
and recomputing the coefficient. Test the upper tail. Use 20,000
cluster bootstrap draws each over trial dates and over source
recording identifiers, refitting the coefficient and the fixed
effects. Report valid resamples only. Seek a gain of at least
five seconds, p ≤ .05 and both intervals excluding zero. The study
randomized treatment order in sets of three but some trials are
missing in the numbered sequence. Within-day exchangeability is an
approximation, not reconstruction of the exact randomization.

## Secondary checks

- Report trial counts and cumulative incidences by 5, 10, 15, 30,
  60, 120 and 180 seconds and the separate B and C contrasts.
  Assess the maximum positive adjusted difference in the long versus
  pooled short cumulative curves **over all integer seconds from
  1 to 180** against its own maximum under the same permutations.
  A signal at a selected second does not replace the primary test.
- Use the full 180 s observation instead of 60. Also repeat the
  60 s comparison after excluding silent trials. Report mean
  observed latency among responding trials. Do not infer that a
  faster response caused more calling, approach or alarm.
- Replace date effects by playback source effects, also condition
  jointly on date and source and show the leave-one-date-out range.
  Use recorded origin IDs as given. Also merge IDs differing only
  by a year prefix for a sensitivity check.
- Confirm treatment and latency columns by internal accounting.
  Report discrepancies and missingness. No positions, coordinates
  or raw recordings will be exported.

This reads receiver behavior experimentally, but the conditions
also differ in repetition rate and spacing. It does not identify
a particular message. Source calls came from territorial trials.
