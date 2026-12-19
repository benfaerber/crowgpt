# 0623 · Plan: is place one dial or several?

Written before anything is run. Ben, looking at the Model layer on the
Accents page (2026-12-19): the West fades as you go east, which reads like a
dialect continuum, and one dial would call French "70% Spanish". Is there a
way to break it down further?

Two questions.

1. **How many dials does place have in the fingerprint?** If regions sit
   along one line, a model allowed one dial guesses the region as well as a
   model allowed five.
2. **Is the interior West a blend of California and the East, or something
   of its own that falls between them only when it is flattened onto their
   line?**

## Data

0349's recordings: 8,759, by 3,061 recordists, with BirdNET's fingerprint
of up to three calls each. Regions are 0326's six, drawn as lines on a map
and not from any sound: California, Interior West, Pacific Northwest,
Midwest, South, Northeast. For the second question Midwest, South and
Northeast are one class, East.

## Dials

Inside each training fold: the fingerprint cut to 64 directions and
standardised; the spread inside regions made round; then the directions
along which the region averages differ, strongest first, each region
counting once. A model with r dials sees a recording's place on the first r
of those and nothing else, through 0348's logistic regression with classes
weighing the same. Folds are by recordist, 0348's way. Scores are balanced
accuracy with each recordist weighing the same, intervals from resampling
recordists, differences paired.

- Six regions, r from 1 to 5, and the plain 64-direction model beside them.
- California, Interior West, East, r of 1 and 2.
- For each region, how well it is told from the rest (ranked) at each r.

## Where the interior West sits

Squared distances between region averages, in the same rounded space,
each estimated from two halves of the recordists so that noise does not
count as distance. From the three between California, the interior West and
the East: how far along the California–East line the interior West falls
(0 is the East, 1 California), and how far off the line it is, as a share
of the California–East distance. A blend is on the line. Intervals from
resampling recordists.

## Controls

- **Made-up recordings** (`dialscheck.py`): regions planted along one line
  must show no gain past one dial and an interior on the line; an interior
  given a feature of its own must show both; labels dealt at random must
  show neither.
- **Labels dealt among recordists**: chance at every r.
- **The recording and not the crow**: every figure again on BirdNET's view
  of each recording's quiet gaps. If the background has the same extra dials
  at the same strength, they may be the place. The audit's sharper control,
  other loud sounds from the same recordings, has no saved fingerprints to
  reuse and is not run here.
- **The fingerprint less the recording**: the six-region contest again with
  what conditions and the quiet gaps predict taken out, 0349's way.

## Bars, set now

**Place has more than one dial** if, for six regions, five dials beat one
by more than 5 points and two beat one by more than 2, both with intervals
clear of zero, and dealt labels sit at chance.

**The interior West is its own thing** if, among California, the interior
West and the East, two dials beat one by more than 3 points with the
interval clear of zero, and its distance off the California–East line has
an interval clear of zero. One without the other is "mixed", and I will say
which.

**It could be the place** if the quiet gaps show the same gain from extra
dials, within the interval, as the calls do.

## Guesses

Six regions: one dial 33%, two 42%, five 50%, the plain model 52%; the
quiet gaps 25% and flat. Three classes: 70% with one dial and 73% with two.
The interior West 0.55 of the way to California and 0.3 of the
California–East distance off the line. So: more than one dial, and the
interior West only weakly its own.

## What it would change

Several dials: the Model layer could be broken into a layer per region,
"how Californian", "how interior", each still a chance with a name. One
dial: the continuum reading is the right one and the page should say so.
