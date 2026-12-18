# 0514 · A burst or a cut?

Challenge the positive 0513 result in several ways. All
tests use the same 200 examples, so they probe measurement
artifacts rather than sample a new population.

1. Match each of the three waveform copies to its long
   recording. Filter **continuous** 12–23 Hz signed audio
   before cropping. Correlate with a direct bandpass on
   the short version in the middle two seconds after
   rescaling and compare burst ratios. Check outside the
   marked interval too. Three calls in two runs.
2. On all 200 clips apply a direct filter at 16 kHz
   without resampling, removing the first and last .5 s
   from summaries. Compare central waveforms and levels,
   exclude the smallest 10% by band RMS and try a finite
   difference of two adjacent bins of 20 ms less on each
   flank. Compare beginnings, centers and ends. Check
   shifting the marked duration to another clip from
   the same deployment. Every center remains at 1.5 s.
   For this test use the original 0512 windows at the
   assigned onset. A tie or a broad center-only effect
   should also occur under reassignment. Include 99,999
   permutations and the real assignment. Target positive
   difference with tail ≤.05.
3. Try to manufacture the signal. Remove power below
   120 Hz before peak normalization, quantize to 16 bits
   and repeat the downsampling and bandpass on every
   example. Compare actual and induced RMS around
   onsets, not just percentages. Test harder clipping
   and a quadratic distortion of the remaining waveform.
   A similar level, timing and signed waveform under
   simple distortion would warrant caution. Measure
   signed coherence with squared high-frequency energy.
4. Clipping in original electronics, field wind, other
   motion, selection for signal-to-noise, and biases in
   predicted onset marks remain possible. Test for
   dependence on a few classes or sites and show both
   results with all clips and omitting shared deployments.
