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

## After looking at development, before scoring the held-out half

Development has 414 people with a near partner. Nothing was found under 5 km
(Δ 0.003, interval −0.037 to 0.046). Likeness did fall smoothly with distance
over hundreds of kilometres, and pitch and harmonic contrast carried it. The
primary test and its bar stay exactly as planned. These choices are now fixed:

- Ridge strength 300. At 30 the conditions model added noise to six of the
  seven measures. Conditions explain 14% of harmonic contrast and 2% or less
  of everything else.
- The regional contrast **S2** (25–200 km minus over 1,000 km) gets the same
  controls as the primary, because development suggests it will matter. It
  counts as **holding** only if, on held-out data, its interval excludes zero
  with Holm p < 0.05, it exceeds borrowed calls with the interval of the
  difference above zero, and its estimate is above zero inside A, inside B and
  across the two archives.
- Intervals for any contrast wider than 25 km resample blocks of 6° by 7.5°,
  since neighbouring small blocks are not independent at that scale.
- **Frozen pitch map (S5, added to the Holm family).** The pitch of a
  held-out person is predicted from where they stood, by averaging development
  people's condition-free pitch with Gaussian weights of 300 km. The test is
  the correlation between predicted and measured pitch over held-out people.
  The control is the same map applied to held-out borrowed calls.
- Regional variants reported without a test: without the Pacific Northwest,
  September to February, March to August, west and east of 102° W, only
  recordings whose single cut-out calls BirdNET scores as American Crow at 0.5
  or more (against ravens and Fish Crows filed under the wrong name), and only
  recordings whose detections are mostly typed as the plain "call" (against a
  different mix of call types).
- **S4** counts as holding only if the spread between regions on crow windows
  survives Holm and is larger than the spread on windows without any bird
  detection from the same files. Two more views are shown without a test: crow
  scores with the empty-window scores removed, and with the seven measures
  removed as well.
- On 400 random excerpts, a filter tilting the spectrum by 6 dB per octave
  either way moved a recording's pitch by 0.05 of a standard deviation or
  less, and so did an echo 12 dB below the call (`channel.py`).
- The embedding view is also shown at every distance, without a test, for
  calls and for borrowed calls.

The held-out half is scored after the commit that adds this line.
