# 0347 · Do caws slow down within a run, by a second detector?

Written before the first run, 2026-12-18.

0141, 0145 and 0148 say American Crow caws spread out as a run goes on: the
last interval is longer than the one before it 68% of the time, about 20 ms.
Those folders share one event detector and were written by one session. This
checks the claim with the call finder of 0326, which shares no code with
them, on 0326's 20-second excerpts of 8,759 recordings.

A run is calls whose silent gaps are all under 0.85 s, with at least a second
of excerpt left after its last call, so the run ended and was not cut off.
Call starts are the finder's own, 10 ms apart at the finest.

Fixed before looking:

1. Runs of four or more calls. Share of runs whose last interval is longer
   than the one before, ties counted half, each recordist weighing the same.
   Replicated if the share is over 60% with a 95% interval clear of 50%.
2. Runs of six or more. The mean of each of the first five intervals. The
   claim is that they rise step by step.
3. The same share as 1 in each archive alone.

Two ways it could be the detector and not the crow, each given its own row:

- A quiet call missed inside a run makes one long interval. If runs fade,
  misses pile up near the end. So: 1 again on runs whose last call is at
  least as loud as the one before it.
- The finder takes the loudest call first and blocks 30 ms either side. Not
  a cause of a late bias that I can see, but the gap rule is varied to 0.6 s
  and 1.1 s to see the share does not hang on it.

Not looked at: why they slow, or whether one bird made the whole run.
