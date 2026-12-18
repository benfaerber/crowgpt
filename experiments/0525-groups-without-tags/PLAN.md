# 0525 · Groups without tags

New test of 0522 on groups of three or four birds in a
related setup. Reference labels used body channels.
Scores use only the first four room channels. Neither
recordings nor individuals are from 0516–0523.

* Before measuring performance, fix a sample of up to
  1,024 audio clips per cohort from the main table with
  available WAVs, sorted by SHA-256 of the UTF-8 string
  "0525/" followed by event ID. Use these for singles.
  Use corresponding marked interval and pose metadata to
  determine whether there was an actual collision. Omit
  from single controls any with another identified bird
  within 10 ms. Use the other table for overlaps of at
  least 20 ms between two birds. Each focal clip includes
  about 10 ms of padding on each side. Remove it equally
  on both sets. Require ≥768 samples afterwards.
* Match each overlap to one single from that cohort, in
  order by file and focal start, without reuse. Use same
  file if possible, then same day, **within** an allowed
  length ratio of [0.8,1.2]. Break ties by absolute log
  duration difference then ID. Keep at most one focal
  example per overlapping episode, prioritizing earliest
  focal onset and grouping transitively shared time.
  Report support and check dates. A strong fixed signal
  would match at least 70% in each cohort with ≥30
  choices, with at least two eligible cohorts. Also
  compare to single-channel entropy and RMS.
* Show the 0523 frozen threshold and unpaired AUC
  within cohort, alternate overlap fractions and the
  first pair of microphones only. Check that the
  acquisition formats and gain do not create the
  separation. Episode and day dependence make large
  event counts optimistic. Additional metadata can
  describe where errors occur but may not enter the
  fixed predictions.
