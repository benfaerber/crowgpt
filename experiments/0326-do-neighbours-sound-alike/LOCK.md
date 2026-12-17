# Changes to the plan made before any similarity was computed

The first full cut of the audio left 483 near person pairs in the held-out
half. On made-up random measures of that size the statistic had a standard
error of 0.022, too coarse for a bar of 0.03. Only counts and random numbers
were looked at. These changes buy more pairs:

1. One isolated call is enough for a recording to enter (the plan said three).
   Call spacing is then missing for recordings with a single call and counts
   as average. Results with at least three calls are reported beside it.
2. Near pairs may cross archives. The far partner that stands in for a near
   partner still comes from the near partner's own archive, quarter and
   format. The test inside A and the test inside B stay as planned, and pairs
   across the two are shown as a third line.
3. Near pairs may be in the same or an adjacent quarter of the year. The
   stand-ins carry the near partner's quarter, so the season gap is equal on
   both sides.
4. Twenty far stand-ins per near partner.
5. Recordings from 2 seconds and quiet gaps from 1 second are accepted.
6. A copy is also looked for among all pairs within 5 km at any date, since
   those are the pairs that could fake the result.
7. Each recording lends its gaps to three sets of borrowed calls. The control
   is their average.
8. Embeddings use up to three calls per recording, reduced to 20 whitened
   directions learned on development.

## Checks on known answers, before any comparison of places

- Synthetic calls in noise at 15–35 dB: all 800 found, pitch within one
  semitone in 97–99.5%, no octave errors, contour within about 0.1 semitone,
  length about 3–6% long, no event found in 20 s of noise.
- Borrowed calls: after a stranger's calls were mixed into another
  recording's background and measured again, the seven recording values
  correlated 0.76–0.99 with the originals (60 recordings, three mixes each).
- Odd against even calls inside a recording: 0.71–0.93 (45 recordings).
- Spectrograms of 12 random recordings: the marked events were caws and the
  pitch track lay on the harmonics.
- BirdNET's American Crow score on single cut-out calls: median 0.88. On cut
  pieces of the quiet gaps: 0.00.
