# 0348 · Can a model guess where a crow was recorded?

Written before the first run, 2026-12-18.

0326 to 0346 asked how much of a crow's voice its place accounts for: about
7% of the differences in pitch between recordists and about 10% of the
differences in roughness. Ben asked the question the other way round. Given
the calls, can a model say the region? Nothing so far has tried.

It uses what 0331 cached and measures nothing new: 8,759 recordings by 3,061
recordists in two archives, seven measures per call (length, where the call
peaks, pitch, its rise, its fall, harmonic contrast, spacing of starts), each
recording's median with recording conditions removed by 0326's cross-fitted
ridge, and three borrowed twins per recording (a stranger's calls mixed into
this recording's own background and measured the same way).

## What is guessed

1. **West or East.** California and the interior West against the Midwest,
   South and Northeast, the sides of 0326. Chance is 50%.
2. **West, East or the Pacific Northwest coast.** Chance is 33%.
3. **Which of 0344's six pieces.** Chance is 17%.

## How

A logistic regression on standardised measures, classes weighted equally,
missing measures filled with the training median. It is the headline because
seven numbers leave little for anything cleverer to find; gradient boosting
is run beside it as a check that this is true.

Five folds, a recordist's recordings all in one fold. The score is balanced
accuracy: the share right in each class, averaged over classes, with each
recordist weighing the same inside a class. For West or East also the chance
that a western recordist picked at random scores more western than an eastern
one. Intervals from 2,000 resamples of recordists.

Three levels, because a visitor would send one clip and the earlier work
averaged over a person:

- one recording (its median call);
- one recordist (their recordings' guesses averaged);
- one call, with a model trained on single calls.

## Fixed before looking

**A guesser exists** if West or East from one recording is right more than
60% of the time on recordists the model never saw (the whole interval above
60%), and it stays above 55% when trained on people found only in one
archive and scored on people found only in the other, in both directions.

**It would be worth putting in front of a visitor** at 75% or better from
one recording. I expect it to fall short: my guess beforehand is 62 to 68%
from one recording and 68 to 74% from a recordist, 45 to 55% for three
sides, 25 to 30% for six pieces.

## Ways it could be the recording and not the crow

- **Conditions alone.** The same model given only the recording's
  conditions (the spectrum of its background, noise, level, season, hour,
  file format) and no call at all. If that guesses the region as well as the
  calls do, a guesser fed whole clips would be reading the background.
- **Borrowed calls.** The model trained on real calls scores each
  recording's twins. A stranger's calls in a western background should be
  guessed western no more often than in an eastern one: the host's side at
  chance, interval including 50%. The same twins should give away their
  donor's side about as well as real calls do, which shows the measures
  survive the mixing.
- **Measures as measured**, without conditions removed, reported beside the
  headline. A visitor's clip would arrive like that.
- **Labels dealt at random** among recordists, to see the pipeline returns
  chance when there is nothing to find.

## Outside check

Xeno-canto was left out of all of the above. The model trained on both
archives, on measures as measured, guesses the side of Xeno-canto recordists
who appear in neither. There are about a dozen western ones, so this can
only agree or disagree loosely.

## State by state

Ben's second question was whether it differs too much from state to state.
For every state or province with 20 or more recordists: the share of its
recordists guessed western, from out-of-fold guesses. Then whether states on
the same side differ from each other more than the luck of who recorded
there would give: the spread of state averages against the same spread with
recordists dealt at random among the states of their side, 2,000 deals.

## Not looked at

Anything that hears the audio itself. A model given spectrograms or
embeddings would have the background to read as well as the crow, and that
is a different experiment with the borrowed-call control at its centre.

## Added before the first run, while writing the code

A twin's donor is drawn from recordings more than 500 km from its host, so a
western host gets eastern donors more often than an eastern host does. A
model that reads the donor's voice, as it should, would then guess the
host's side at less than chance. So the borrowed-call check is read with the
donor's side held fixed: among twins whose donors are all western, and again
among those whose donors are all eastern, the chance that a twin in a western
background scores more western than a twin in an eastern one. Both should be
50%, interval including it. The unstratified figure is reported beside them.
