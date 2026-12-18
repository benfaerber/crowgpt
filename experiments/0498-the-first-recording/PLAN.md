# 0498 · Which recording opens the sequence?

Names in the second finch task have a 12-digit suffix.
Reading these as **six two-digit indices** matches all
480 positions in the 80 DC filenames of listener 5's
reversal to some adult recording of that type and voice.
This does not establish where or whether those recordings
occurred. Check the proposed first one directly against
the available stimulus spectra.

* The archive includes 40 DC, 70 Te and 40 Th matrices
  for the **training** speakers only, 196 bands by up
  to 350 time bins of an opening sound. Read only literal
  numeric buffers and names with all offsets checked,
  no object deserialization. Verify two copies of each
  matrix. Independently index the adult WAV archive using
  type, speaker and recording number at the end of each
  name. Report ambiguous or missing matches separately.
* Use stereo average, a Gaussian analysis window of about
  19 ms and a hop near 1 ms to approximate the spectral
  analysis. Compare **each** candidate of that type and
  voice to the spectral matrix by normalized correlation
  of log magnitudes after limiting dynamic range to
  60 dB below the peak. Take the first 350 ms or the
  end of the signal, excluding any all-zero padding
  columns of the reference. Penalize disjoint lengths by
  including both curves with silence padding. Allow a
  time shift of up to ±10 ms. Keep the same method for
  all references.
* For each position in the proposed sequence, report
  exact top matches among eligible recordings, ties
  split. Check position one vs positions two to six and
  chance under uniform choice. Target at least 90%
  top matches for the first position overall with at
  least 75% in each type. Also compare length alone
  and repeat with each channel separately. Audit the
  indices in all other task 2 filenames against the
  library. Duplicate leading tokens and overlapping
  recordings may matter when interpreting novelty.
* We have looked at name coverage, several sample sizes
  and some spectral ranges. Any changes to the comparison
  after seeing scores are exploratory. Even a match cannot
  validate later parts of the six-second trial, or check
  delivery at the apparatus.
