# 0322 · Plan: do other birds go quiet after crows call?

Written 2026-12-17, before any songbird activity was compared across a crow
bout. So far only events, people and species names have been counted.

## Question

1. **Primary.** Do songbirds call less (or more) in the six seconds after a
   crow calling bout than in the six seconds before it, beyond the change seen
   around call-free moments in the same recordings?
2. **Second, only as strong as its sample.** Is that change larger after
   alarm-like bouts than after other bouts of the same loudness, number of
   crows and length?

Songbirds eavesdrop on alarm calls, so they could judge what a crow call
signals without any human label. Two-sided: a crow is also a nest robber, and
small birds may call more at it.

## Data

Species timelines from 0321 (3 s windows every 1.5 s, all species). American
Crow recordings are the test. Nineteen other crow and raven species are the
development half: instruments are built and chosen there. The 12 people who
appear in both are removed from development. Counted so far, before the finer
checks: 899 bouts from 321 people for American Crow, 943 bouts from 158 people
for the others.

## Moments

* **Bout.** A run of at most 8 windows where any Corvus scores 0.1 or more and
  at least one reaches 0.5, with three windows below 0.1 on each side. Inside
  it, single sounds are cut out and judged alone by BirdNET (0321's counter,
  with its loudness gate set from the whole stretch, so that before and after
  are treated alike). The bout runs from the start of the first judged caw to
  the end of the last.
* **Before and after.** Six seconds each, 0.3 s clear of the bout. A moment is
  dropped if any judged caw (0.2 or more) falls in either.
* **Call-free moments.** Placed in crow-free stretches of the same recordings,
  with a gap as long as one of that recording's bouts, up to four per
  recording, not overlapping, and put through the same checks.
* **Dropped alike for both.** Digital silence or joins, audio seen before,
  no coordinates, background level moving by more than 6 dB.
* **Songbird present.** A songbird expected at that place by BirdNET's range
  model scores 0.25 or more in one of the six windows around the moment, on
  either side. Crow sounds can be mistaken for grackles and the like, so any
  species that 0.5% or more of clean isolated caws score at 0.1 is not counted.

Every rule is the same read forwards or backwards in time, so selection alone
cannot produce a difference between before and after.

## Outcome

Activity before is B, after is A. The change is D = (A − B) / (A + B), from −1
(silent afterwards) to +1. D = −0.11 is 20% less, −0.14 is 25% less. Moments
average within a person, then people average equally.

Three ways to measure activity compete:

* `named`: highest score of an expected songbird in each 3 s window, zero
  below 0.1, averaged over three windows.
* `busy`: share of 20 ms frames where 2.5-10 kHz is 6 dB or more above that
  side's own 10th percentile.
* `notes`: peaks per second in that band, with 6 dB prominence.

## Choosing the measure, on development people only

* **Crow added.** Whole bouts from quiet recordings with no songbird are added
  to call-free moments that have songbirds, 10 dB below to 20 dB above the
  songbirds. The whole pipeline runs on the mixture, including finding the
  bout. No bird can react. Half of the mixtures also get a simulated automatic
  gain that turns the recording down under loud calls and takes 2 s to
  recover, as phones do. The D left over is the detector's own.
* **Silence added.** In call-free moments the songbirds after the gap are
  removed down to the background. That gives the D of a full hush, and how
  well each measure sees it.
* Take the measure with the largest full-hush D divided by its spread between
  people at call-free moments, among those whose crow-added D is within ±0.05.
  If none is, take the one nearest zero and say so.

No real bout's D is computed until this choice is committed in settings.json.

## Primary test

E = mean over American Crow people of D at bouts, less the mean over people of
D at call-free moments. 95% interval and p from 10,000 bootstraps of people,
keeping each person's bouts and call-free moments together.

**Passes** if all hold: the interval excludes zero; |E| is at least 0.06; the
interval still excludes zero after subtracting the crow-added D with its own
error; and people who have both kinds of moment give the same sign.

* Passes: other birds change their calling when crows call. Then they can be
  used as judges and question 2 matters.
* Does not pass and the interval lies inside ±0.12: a null worth acting on.
  Songbirds in these recordings are not a useful judge of a crow call.
* Does not pass and the interval is wider: underpowered. State what would do.

The other species are scored the same way afterwards as a replication. Their
real bouts play no part in choosing.

## Question 2

**Alarm-like** is a head trained on the hand-labelled American Crow segments:
mobbing or scolding against every other labelled call. It sees only caws cut
out and placed in silence, in training and in use, because the surrounding
songbirds would otherwise leak into the score. It is checked across unseen
recordists, within one-crow segments, before use. If that AUC is under 0.70
question 2 is reported as not testable. The cut between alarm-like and other
is the score that best separates the labelled segments.

Test: D at bouts regressed on alarm-like (yes or no) with caw loudness above
background, crowd score (0109), log bout length and number of caws as
covariates, each person weighing the same. Bootstrap over people. It counts
only if the interval excludes zero, |difference| is at least 0.12, and the same
recordings' call-free moments do not show it too. Other readings: the score as
a continuous number, and mobbing, scolding or alert pooled as the project's
"alarm call".

Questions 1 and 2 are one family of two, Holm corrected.

## Controls reported with the result

1. Crow-added D by loudness, with and without automatic gain.
2. Background level, after less before.
3. Faint crow left in the windows: highest Corvus score after less before.
4. Half the call-free moments in the bout role, to check that p is honest.
5. Three-second and nine-second versions, 0.03 instead of 0.1 for "no crow",
   songbird presence at 0.5.
6. Whether the change is already under way in the last three seconds before
   the bout. That would point to a shared cause.

## Known limits, accepted beforehand

A hawk, a person or a car can silence the songbirds and set off the crows. A
fall after the bout is then not a response to the call. The crow was there
before it called. Recordists choose moments when the crow is clear. Six
seconds cannot show a slower response. BirdNET names songs better than the
thin alarm notes small birds give at a predator.

## Settled before any real bout was scored

Added 2026-12-17, 01:10. No D has been computed for a real bout of either half.

* **Measure: `notes`.** Emptying the songbird band after the gap gives
  D = −0.93, three times its spread between people (0.30, 67 people). Crows
  added where no bird could react leave +0.020 (−0.001 to +0.040, 153 mixtures,
  48 people): the detector alone finds slightly more notes after a crow, not
  fewer. `named` is the second reading (sensitivity 1.4, crow-added −0.014).
  `busy` is discarded for good: with half the song removed it rises.
* **Levels.** The first 320 mixtures used 10 dB below to 20 dB above the
  songbirds. Real development bouts are 4 to 37 dB above them, median 21, and a
  crow below the songs is not found at all. A second set of 480 at 5, 15, 25
  and 35 dB replaced the first. Both sets choose `notes`.
* **Windows.** The six windows measured around a moment do not sit on the scan's
  grid, so they must also score below 0.1 for Corvus themselves.
* **Confusable songbirds.** None of 1,189 clean caws set off any songbird name
  often enough to be ignored, so no species is dropped.
* **Alarm-like head.** AUC 0.93 (0.90 to 0.95) across unseen recordists in
  one-crow segments, and 0.91 (0.87 to 0.94) against alert calls alone.
  Question 2 can be asked.
* **Question 2, "the same recordings' call-free moments do not show it".** Those
  moments take the mean traits of their recording's bouts. The result does not
  count if their interval also excludes zero with the same sign.
* **False alarms.** With call-free moments in both roles p fell below 0.05 in
  6.8% of 400 trials, a little more than it should.
* **By eye.** 16 bouts and 16 call-free moments from different people were drawn.
  All 16 bout edges sit on the caws. A faint earlier crow was missed in two. A
  songbird is visible in 15 of the 16 call-free moments.
* **A bug found in a dry run with random numbers in place of D, 01:25.** The
  second pass over a bout redraws its caws with a slightly different loudness
  gate, so the first caw could start 10 ms before the bout and throw the whole
  moment out as "crow in the quiet part". Caws whose peak is within 0.3 s of
  the bout now belong to it, and only caws that reach into the measured seconds
  count as strays. `notes` is still chosen; the numbers above are from
  the corrected rule.
