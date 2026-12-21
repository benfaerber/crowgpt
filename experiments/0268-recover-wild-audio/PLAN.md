# Can we connect 0260 to the original recordings?

The wild table lists times and lengths but gives no direct recording
key. We now have the list of IDs for the entire collection. An inventory
found local files for 353 of the 354 listed Xeno-canto IDs. The other
collection has no exact matches in the local catalog.

## Before measuring the waveforms

* Limit the search to those exact IDs. The block ID can link distinct
  days. Use one exported file at a time. From a preliminary look at
  timestamps, try the catalog clock as the END of the original recording
  on a Central European clock converted to UTC. Allow the day to roll
  over. Subtract decoded file duration and allow 1 s on each side for
  rounding in the export. Flag multi-candidate files and leave them out.
  Keep track of excluded or unparsable dates and times.
* Choose alignment settings on the first quarter of recordists by a
  stable hash. Keep the rest separate until the algorithm and metrics
  are written down. Check whether there is a typical subsecond offset.
  Use call edges to find a common shift per exported file and save
  coordinates on the original timeline. A clock match alone is provisional.
* For an independent check, use **only the first call** to fit a shift
  and predict the acoustic contrast at subsequent boundaries. Compare
  with displaced boundaries either side of the prediction. Include weak
  matches and report clipping. Weight by recordist and report a cluster
  bootstrap interval. Also try a wrong-recording control that goes through
  the same search. If the advantage is clear on at least 30 held-out
  recordists, retain these as approximate alignments, including flags for
  uncertainty and information about which calls entered the search.
* Keep all links and audio under data/. Save counts and diagnostics here.
  These are archival segments that were selected, cut and annotated by
  people. They can be used to test structured sound changes. A cut at
  either end of an excerpt might not be a true start or stop. Never use
  all-call alignment to claim prediction of the future.

This is a measurement experiment. It cannot attach a speaker identity
or a meaning to a call.
