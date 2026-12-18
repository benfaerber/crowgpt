# 0522 · Microphones only

Can the four wall microphones distinguish a single vocal
segment from a two-bird overlap, given two labeled intervals
of similar duration? Use the 0520 comparisons including
its failures. Drop both on-animal channels at scoring time.
The smaller study compares within each continuous recording.
In the larger one the single-voice controls come from
one day, while the two-voice trials span seven. Only four
comparisons occur in the same file. Treat any aggregate
separation there as a lead.

* A single stationary source with a fixed transfer to
  each microphone has roughly the same spatial pattern
  at a given frequency across frames. Measure departures
  using 512-sample Hann frames, hop 128 samples, entirely
  inside the labeled time. Remove channel DC, keep
  700–3,200 Hz and use the four channels together.
  At each Fourier bin, subtract the largest eigenvalue
  of the 4×4 complex cross-product matrix from its
  trace. Divide the sum of the residuals by total
  trace. A larger residual picks the two-voice clip.
  Omit comparisons with fewer than three frames in
  either member. Primary target ≥75% separately in
  each group, counting ties half.
* Compare to single-channel spectral entropy, RMS and
  to the same measure on two microphones. Also try half
  and twice the frame length, always using quarter hops.
  Separate by the label of the single, by date of the
  double, length match, and by fraction of the true
  overlap where both labels have separate bounds.
* Extra sources of residuals include body motion,
  echoes, rapidly varying syllables and background noise.
  There is no detection stage. No speaker labels at
  test time beyond supplied segment boundaries.
