# 0376 · Which roost morning is closer to takeoff?

Wild jackdaw roosts. The original study reported increasing calling
before departure, variation with departure time and experimental
playbacks. A prospective distinction remains. Given the **same
roost at the same number of minutes before sunrise** on two mornings,
and neither flock having made its first group departure, is the
louder one about to leave? Does a recent rise improve the answer?

The per-second calling-band power covers the hour ending at the
largest group departure. The first departure can be earlier. We
have seen the study conclusions, example rows, timestamps, sample
sizes and summary tables. We have not scored any forecasting rule.
Use only the unnormalized per-second values and the independent
table of the **first** departure time to define the primary endpoints.
Never predict from the recording length, sample index, normalized
power, hour slope, total travel time, weather measured around
departure or the location of an endpoint.

## Matched predictions

Set ticks every five minutes relative to sunrise (…, −20, −15, …).
Only consider a clock tick if the previous 15 minutes of data are
present and the first recorded group departure is at least two
minutes away. Predict which morning sees a first departure **2–6
minutes ahead** versus one **at least 12 minutes away** at the
same tick in the same roost series. Use the published whole minute
offsets. Take the previous two minutes of the power series up to and
including the tick. Compare two rules fixed without fitting.

1. Higher mean dB/Hz in those two minutes.
2. Larger difference between that mean and the mean over the
   first ten minutes of the 15-minute history. This skips three
   minutes between the two windows.

Each eligible early morning has a single tick. Compare it with
each eligible late morning, ties half. Average comparisons within
each early morning, then early mornings within a roost series, then
all contributing series equally. Never compare roosts directly.
Keep the two CR series separate for matching but combine them into
a single unit for uncertainty. For each score test the upper tail
by all possible sign reversals about .5 of whole roost contributions.
Use 20,000 bootstrap draws over those units keeping the matched
mornings together. Treat the five possible independent units and
any repeated birds as severe limits on inference. With two tests
apply Holm correction and report the minimum attainable p. Call a
score promising descriptively if it reaches 70%, at least four
sites contribute and no site falls below chance. Even a consistent
effect may not admit a conventional significance claim.

## Checks

- Report all tick counts and leave one site out in turn. Repeat at
  7–11 minutes against ≥17 and 12–16 minutes against ≥22, also with
  a single minute against ≥7 at a one-minute horizon without coarse
  time ticks. Report a median instead of mean level. Compare the ten
  earlier minutes alone and limit to matched rain status.
- Directly audit the per-second time axis against both departure
  tables. Check the first minute of reported loss of birds in the
  binned occupancy curve for the available sessions. As a sensitivity
  analysis require no reported loss of birds through the tick and
  agreement with the time of first departure within one minute.
- For a practical check, **without access to a comparison morning at
  test time**, use a threshold learned on the other sites. On a
  five-minute grid predict a departure in 2–6 minutes versus ≥7
  minutes. Fit a threshold for equal weight on the two classes,
  maximizing training balanced accuracy with higher thresholds
  breaking ties. Pool all ticks for training, hold out both CR
  series together. Compare the level rule, the rise rule, and a
  pure clock rule (later relative to sunrise). Report every alert
  and every miss across sites by confusion counts, plus the first
  alert per morning. Record the all-quiet baseline. This finite
  history ends at departure and cannot estimate false alarms over
  a full night.

The data are published power measurements, not individual calls.
The exercise measures statistical information before known group
departures, with no evidence a particular animal said “leave now.”
The release contains no independent dates for final confirmation.
