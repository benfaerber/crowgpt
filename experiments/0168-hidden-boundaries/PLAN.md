# Can rhythm reveal a hidden break?

Motivated by the 0162 same-file drop comparison. Test a frozen rule.
Take the last onset interval before and first interval after an observed
break between consecutive 4+ call trains. Compare with those either side
of a fake break after the same number of calls inside another train
in the same recording containing at least two further calls. Hide the
middle interval entirely. Choose the pair showing the larger speedup,
splitting ties. Average controls per real example, then examples per
file, files per recordist. Compare all eligible controls except the
second train of the real pair. Assess robustness to differing level,
spectral similarity and target species and half-amplitude onset times.
Test controls that have equally many notes available on both sides.
Repeat with the trailing-rise detector and vary the gap cutoff. Show
a separate single-window balanced accuracy. Give no model access
to length of the pause, absolute time, waveform, speaker labels,
number of calls or recorded context.
