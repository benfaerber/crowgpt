# 0349 · Does BirdNET's fingerprint of a call place a crow better than seven measures?

Written before the first run, 2026-12-19.

0348 guessed West or East from seven hand-chosen measures of a recording's
calls and was right 69% of the time. Ben's question: is there more to an
accent than pitch and roughness, and would a learned description of the call
find it? 0326 left a hint that it might. People close together were more
alike in BirdNET's view of their calls than in the seven measures, and
borrowed calls were not.

Nothing new is measured. 0326 stored, for each of the 8,759 recordings,
BirdNET's 1,024 numbers for three things:

- **its calls**: the three clearest, each cut out and centred in silence;
- **its quiet gaps**: pieces of the same recording with no call in them;
- **a twin**: a stranger's calls from more than 500 km away, mixed into this
  recording's own background, then cut out the same way.

## What is guessed and how

The three guesses of 0348 on the same recordings, folds and scoring: West or
East, three sides, and 0344's six pieces. One recording and one recordist;
there is one fingerprint per recording, so no single-call row.

The fingerprint is cut to its 64 strongest directions (found in the training
folds only), standardised, and given to the same logistic regression as
0348. 256 directions is run beside it as a check that 64 was not the limit.

## Fixed before looking

The fingerprint can win for the wrong reason: the cut-out call still has the
recording's own hiss under it. So the claim has two halves and needs both.

**The fingerprint places a crow better** if, on the same recordings,

1. West or East from one recording beats the seven measures by more than
   3 points, the interval of the paired difference clear of zero; and
2. the gain is in the voice. Twins scored by a model that never saw their
   host, with the host's side held fixed: a western stranger scores more
   western than an eastern stranger more often by fingerprint than by
   measures, interval of the difference clear of zero.

**It is reading the background** if, with the donor's side held fixed, a twin
in a western background scores more western than one in an eastern background
with an interval clear of 50%, in either group of donors. 0348's measures
gave 49% and 50%.

**There is more to an accent than the seven measures** if the fingerprint
still guesses West or East above chance after everything the seven measures
can predict of it, linearly, has been taken out (fitted in the training
folds), interval clear of 50%, and the twins say the same: donor's side above
chance with the host's side fixed.

**Worth showing a visitor** is still 75% from one recording, and now also
needs the background check to come back at chance.

My guess beforehand: 72 to 78% from one recording, the quiet gaps alone 60
to 68%, a small leak from the background (52 to 55%), and a real but smaller
gain in the voice than the headline suggests.

## Beside it

- **Quiet gaps alone**: the same model on BirdNET's view of the gaps. What a
  recording says about its region with no crow in it, as BirdNET hears it.
- **Labels dealt at random** among recordists.
- **Across archives**: learned on people found only in one archive, scored on
  people found only in the other, both ways.
- **Fingerprint and measures together**, to see whether they hold the same
  information.
- **Xeno-canto** recordists found in neither archive, as in 0348. About a
  dozen are western.

## Not looked at

What the extra information is. If the fingerprint beats the measures in the
voice, this says that something is there and how much. Naming it is another
experiment.

## Added before the first run, while writing the code

Five things the plan above left open. None was chosen after seeing a result.

- **Which model scores a twin.** A twin's donor is somebody else's recording,
  and in four folds out of five that recording was in the training set with
  its true side. A model with 64 inputs could recognise the donor instead of
  reading a western voice. So each twin is scored twice: for the voice, by
  the model that never saw the donor; for the background, by the model that
  never saw the host. Twins whose host and donor fall in the same fold were
  seen by neither and are reported as a check. 0348 scored every twin by its
  host's model, which mattered less with seven inputs.
- **Who weighs the same.** The recordist being guessed at: the donor for the
  voice, the host for the background.
- **One figure for the voice.** The chance that a western stranger scores
  more western than an eastern one is taken among twins in western
  backgrounds, again among twins in eastern ones, and the two are averaged.
  The fingerprint's gain over the measures is the difference of those
  averages, resampled together.
- **The same twin for both.** BirdNET heard one twin per recording, the first
  of the three that were measured. The measures are scored on that twin and
  not the other two. 8,641 of 8,759 recordings have it.
- **"Everything the seven measures can predict"** is a straight-line fit from
  the seven measures, and a flag for a missing one, to each of the 64
  directions, fitted in the training folds. Call spacing is missing for the
  1,364 recordings with a single call.
