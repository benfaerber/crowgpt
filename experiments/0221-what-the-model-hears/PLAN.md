# What makes the rattle detector transfer?

The model trained on a different species ranked recordings well
even using the quietest window. Short recordings may contain rattles
in every window. With the frozen 0213 model, compare the strongest
rattle train in each 0215 positive recording to the highest-scoring
3 s window at least 150 ms away from *every* qualifying pulse train
if one is available. Check near duplicates of the same event.
Report how many recordings qualify. Do not presume unmarked sections
are silent or free of undetected rattles.

Reconstruct the middle eight actual pulses of each qualifying 0215
rattle, using the exact same 42 ms snippets, with short cosine tapers,
in every timing condition. Fit the whole group in the center of a
3 s window with silence outside. Normalize to identical RMS. Contrast
the original intervals against 12 randomized patterns with gaps of
varying lengths preserving first start, last start, pulse contents,
order, total energy and count, and no overlap. Also try exact even
spacing, reversed order of pulse sounds, spacing at half or twice
the rate (enforce 44 ms minimum), one homologous pulse repeated,
and a segment with randomized Fourier phases at fixed spectrum.
Include eight regular snippets from a similar-duration caw as a
timbre control.

Primary question is whether the original timing beats jitter on
reserved dates. Secondary controls ask what remains without a
regular envelope or when pulse content changes. Use score differences
per date with sign flips. These are changes in a model's predictions.
No playback to animals.
