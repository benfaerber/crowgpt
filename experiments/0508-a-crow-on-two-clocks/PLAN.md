# 0508 · Can we align a crow on two clocks?

There are ten hour-long mono microphone traces on wild
carrion crows, and 20 longer triaxial movement files with
flight and nest labels in another part of the local
corpus. A pre-existing note reports one likely match by
low-frequency sound, with near identical file IDs, an
offset around half a second, and correlation .81.

Can we recover that match without the names, find any
others and verify the time base independently?

* Never use behavior or call labels in matching. For
  reproducible ordering sort filenames within each set.
  Work on 200 ms frames. Use RMS in the 20–200 Hz audio
  band and movement measured by vector RMS after removing
  slow changes in acceleration. Log transform to limit
  leverage, clip outliers. Search all 200 pairs and all
  lags admitting at least 20 minutes of overlap. Only
  score every other minute initially. Require r≥.55,
  at least .15 over the next trace for that microphone,
  and r≥.5 on the unused minutes at the same lag. Also
  require coherent evidence in both halves of a match,
  r≥.40 separately. Show the full ranking summary.
* For every match, refine to 20 ms at the winning offset
  only, up to two seconds either way. Measure change in
  best offset across six consecutive ten-minute intervals,
  contrast the best lag to shifts by a full minute and
  check dynamic vs static, and low vs voice-band energy.
  Report any unstable regions. Compare with the prior
  note and check file identity afterwards.
* Summarize behavior and acoustic annotations only once
  the joins are frozen. Audit recordings' lengths, sample
  rates and repeated behavior labels. Keep unknown behavior
  distinct from a confirmed negative. A vocal label need
  not identify the bird carrying the tag. This is an
  instrumentation test, without a planned test of the
  birds' responses.
