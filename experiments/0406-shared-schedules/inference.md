# Schedule reconstruction choices

The playback-only inspection found 6–7 long runs per recording,
with a clock about 30 parts per million slow. The first long
run in several 1 s sessions closely matches the first half of
a 0.5 s session after rescaling. Some lower-rate presentations
contain a subset of those times. We used the complete playback
patterns to identify the grid and approximate rate groups,
so the following test measures local reconstruction, conditional
on this inspection. The new responses have not guided the choice.

1. Detect runs in continuous segments separated by at least 240 s,
   with 150 or more playback starts and duration at least 900 s.
   Within each target run leave 60 s at both ends unscored. Divide
   the interior into chunks of roughly 20 min. The step is 1 s
   for the first five sessions in chronological ID order and
   0.5 s otherwise.
2. Hold out every other 90 s block with a 4 s guard at the edges.
   Fit grid phase and drift on the other parity. For each other
   recording with the same nominal slot occupancy and a different
   living subject, find matching donor runs by correlation on
   the calibration slots alone. Require at least 12 aligned starts
   and calibration F1 ≥ .67 on the overlap. Give a donor one vote,
   with weight increasing with calibration agreement. Use the
   majority assignment in the unseen blocks, then swap roles.
3. The approximate 10% group includes 2001, 2002, 2004, 2005,
   2007, 2008, 2009, 2011 and 2012. The 6.7% group includes 2013,
   2014 and 2015. The 5% group includes 2003, 2016 and 2017.
   Session 2010 is intermediate and has no other ~7.5% stream.
   Use the 6.7% group as donors for it and report separately.
4. Report the proportion of playback starts covered, the fraction
   matched at 80 ms and the fraction of predictions confirmed by
   a playback start. Count all detections, including double events
   and any between slots. Previously seen patterns can make
   presentation timing similar even without genuine experimental
   randomization. No exposure designation uses the listener's
   response or the acoustic features of a playback.
