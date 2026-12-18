# 0385 · Identify callers in time, before deciding where to cut

Previous continuous listeners found call intervals before assigning
names. Can we do better at finding **two named birds starting close
together** by learning a separate time series of call starts for
each bird? Use the same recordings, names and date splits as 0356.
0358's additional waveforms have not been analyzed. Their timing
labels have been inspected in earlier work. This is a new audio
test on familiar individuals, not a new social network.

## Models

1. **Independent voices.** On each training split, cut isolated
   single-bird non-song calls (at least 50 ms clear at both ends)
   in the 20 ms power measurements used by 0356. Add them to
   sound drawn from unmarked training intervals. Vary arrival
   times, gain and spectral balance. Mix identities at random within
   a colony, including repeats, without observing any real pair
   labels, pairings, sex or co-occurrence frequencies. Include
   unmodified background windows. Predict onset and activity for
   every individual. Train on both colonies jointly.
2. **Natural context.** Same architecture. Half natural sequences
   with supervision on named individual calls including nearby calls
   and repeats, half independent training examples. Omit ambiguous
   intervals from the natural loss. This can learn local history,
   including which birds already call near one another. Use as a
   secondary comparison. Do not use any group participant lists
   in either network's supervision.
3. Learn four networks of each type leaving out whole calendar
   folds, as in 0356. No selection of models or stopping points by
   accuracy. Use every training step. At inference process the
   entire recording, including song and background. Restrict
   candidate names to the known colony. Each development recording
   gets the model that never trained on its date. For additional
   dates average the four posterior tracks, as in 0358.

## Comparing three listeners

Compare the independent voice network to 0374 on the identical
timeline. The natural-context model is diagnostic. No observer
times at prediction. Use a common event definition for scoring.

- For each bird find local peaks of onset evidence, at least
  120 ms apart for the same individual. Form unordered pairs of
  different birds beginning no more than one second apart. Score
  by product of peak strengths. Use a low floor of .05 on each
  peak to limit computation. For 0374 take each assignment's learned
  weight across its separate and overlap branches. Time is the
  earlier start for a separate-call pair or the start of a joint
  proposal. Resolve multiple guesses in all methods by greedily
  keeping the strongest, suppressing *all* weaker guesses at
  earlier-start times within 250 ms of an accepted guess.
- Reference events are all combinations of two named non-song
  callers with starts within one second, and short two-name overlap
  marks as in 0360 (at most one second). For each ranked proposal
  require the exact unordered names, same recording and earlier
  start within 150 ms. Assign the nearest unclaimed reference at
  most once. A hit locates a moment with both birds, without
  claiming correct boundaries, a reply or an intended addressee.
- Primary endpoint is correct discoveries in the first **five
  proposals per recorded hour** ranked separately by colony, with
  the budget rounded up. Count an unfilled slot as a miss. Sum
  correct and budget across colonies. Also give average precision,
  precision at 1, 10 and 20 per hour, true partner counts, timing
  alone, and results by separated calls versus overlaps. Report
  date resampling intervals for the primary and change, with
  predictions fixed and budgets recalculated for sampled hours.
  Use 10,000 paired draws within colonies. To call it a useful
  improvement require at least half right, a positive gain with
  the interval above zero, and no decline in either colony.
- Assess **named starts alone** with the same 150 ms tolerance,
  giving both birds on a joint mark its start as a reference time
  for this task. Report average precision by colony. For 0374
  include separate name proposals and overlap name assignments.
  Pool duplicate guesses at the same event and bird by maximum.
  This scoring is intentionally different from the strict interval
  tests of 0356 and 0369, so earlier results are not comparable.

## Additional dates

Lock all primary choices now. Repeat on the 0358 recordings without
altering training, thresholds or reference definitions. Do not combine
with development results. Even excellent event recognition would
not establish partner status from a single interaction. A separate
network-level assessment will keep the labels and decisions apart.
