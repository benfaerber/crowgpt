# Acoustic check, frozen after 22 development recordists

The catalog gives one candidate for 577 of 796 exported files. There
are 219 with none. A metadata-only check suggests that some unlisted
originals could also be plausible. Keep those out of this experiment.
Use 135 files from the development recordists to choose the method.
With a shift fitted from the first call alone, subsequent boundaries
averaged about 18 dB of inside minus outside contrast. A shift of zero
averaged under 1 dB. Different exports from the same original can have
different shifts. Keep the initial search from −1 to +1 s.

* Use audio resampled to 16 kHz, 400–5000 Hz pass band, 20 ms power on
  a 5 ms grid. Compute mean dB from 15 to 95 ms inside each edge minus
  the corresponding outside mean. Average start and end. An unavailable
  contrast counts as zero. Keep the original file-length estimate from
  the header for clock linkage. Flag large decoding differences.
* Search for maximum signed contrast for the first call alone, requiring
  its two edges to be in bounds. No constraint or score from later calls.
  In validation use **all** unique multi-call exported files, including
  those with weak matches. Average contrasts on all remaining calls in
  each file. Compare with the mean after displacing all of the remaining
  boundaries by −300 and +300 ms. The target is the difference, averaged
  over files per recordist, then over recordists. Bootstrap whole
  recordists 20,000 times. Require a positive lower 95% bound and a
  positive lower bound against the wrong originals in the next check.
* For each file choose at most 20 other originals from the same split by
  a different recordist. Use the closest log lengths among originals
  long enough to contain the sequence at its proposed time. Use exactly
  the original clock predictions and the same first-only shift search
  in each. Report the number of files that lack a control and the mean
  contrast difference among paired files. These controls may have real
  caws, even at roughly the same pace.
* Also align each full set of boundaries, **for retrospective use**.
  Save both shifts and scores for all candidates. Flag a conservative
  subset for inspection with two or more calls, in bounds, full contrast
  at least 8 dB, mean subsequent contrast at least 6 dB using the first
  shift, and shifts agreeing within 30 ms. Report how often these
  criteria pass in the wrong recordings. They are heuristics. Do not
  interpret their pass rate as a posterior probability or use the
  subset to estimate calling dynamics without sensitivity checks.

The first-only shift can search into later audio. This experiment
tests a correspondence to acoustic edges. It is not an online detector.
