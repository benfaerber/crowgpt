# 0346 · Is the high-pitched patch in Appalachia Fish Crows?

Written and committed before any pitch was compared by Fish Crow presence.

## Question

[0344](../0344-pitch-regions/README.md) found one piece of the map, from
Virginia and Maryland through North Carolina to Ohio and Tennessee, where
American Crow calls are 0.67 semitones higher than in the pieces around it
(627 people, both archives separately). The Accents page names it and warns
that it may be Fish Crows filed under the wrong name: they live along that
coast, call higher and shorter, and are the species most often confused with
American Crows. Is that what the patch is?

## What has already been seen

- 0344's contrast itself and its piece of the map.
- 0326 already refused every recording in which BirdNET named a Fish Crow at
  0.25 or more, and never took a call from a window BirdNET gave to another
  species at 0.1 or more.
- While sizing this plan: the corpus holds 107 downloaded recordings filed as
  Fish Crow (91 from Xeno-canto, 16 from elsewhere). BirdNET named a Fish
  Crow somewhere in 90 of the 91 Xeno-canto ones. It was run on those without
  its location filter, and some may be recordings it was trained on.
- 3,821 of the 6,442 archive A recordings in the sample, from 654 of 2,007
  people, have their observer's checklist on disk from 0329, and about nine
  in ten are complete lists. Whether those lists name Fish Crows has not been
  looked at, here or in 0329.

No pitch has been compared by Fish Crow presence, by checklist or by any
stricter filter.

## Data

- 0344's sample and six-piece map as committed. The patch is piece 3; "around
  it" means pieces 2 and 5, the two it touches, as in the published contrast.
- 0329's checklists: every species the observer listed on the outing a
  Macaulay recording was made on. An independent witness, since nobody's ear
  for crow calls decides what goes on it but the observer's own.
- BirdNET's stored detections, floor 0.1.
- The 107 recordings filed as Fish Crow, and Xeno-canto's American Crow
  recordings from the East already measured in 0326.

## Tests

**0. Same numbers first.** The code must give 0.67 (A 0.73, B 0.65; 627 and
1,407 people) before anything else is read.

**1. Away from Fish Crows, by place.** Every complete checklist on disk, from
any observer, is laid on the hexagon map. A hexagon is *clear* if it has ten
or more complete lists and none names a Fish Crow, *Fish Crow country* if any
list names one, and unknown otherwise. The contrast is measured again using
only clear hexagons on both sides, in each archive and pooled, people
resampled 4,000 times. Inside the patch, Fish Crow country against clear
hexagons, and the slope of a person's pitch on the share of lists naming Fish
Crow in their hexagon.

**2. Away from Fish Crows, by outing.** Archive A recordings with a complete
checklist: the contrast among outings whose list names no Fish Crow. Inside
the patch, outings that name one against outings that do not.

**3. Stricter listening.** The contrast with every recording dropped in which
BirdNET names a Fish Crow at any stored confidence, in each archive.

**4. What Fish Crows measure like.** The recordings filed as Fish Crow, cut
and measured with 0326's code, taking calls from windows BirdNET gives to
Fish Crow. Their pitch, length and harmonic contrast as measured, one value
per person, against Xeno-canto's eastern American Crows measured the same
way. Then the share of Fish Crows the patch would need to explain its gap,
worked out separately from pitch, length and harmonic contrast. A mixture
predicts the three shares agree.

**5. How many slip through.** Of the recordings filed as Fish Crow, the
number that would have passed 0326's filter and yielded a call. Reported
separately for those recorded in 2024 or later, which BirdNET cannot have
been trained on. And the share of American Crow recordings refused for a Fish
Crow, in the patch and around it.

## Verdict, fixed now

**Not Fish Crows** if all three hold: test 1's clear-hexagon contrast is
positive with a pooled interval excluding zero and the same sign in both
archives; test 2's is positive with an interval excluding zero; and test 3's
holds in both archives with both intervals excluding zero.

**Fish Crows, at least mostly** if test 1's clear-hexagon contrast is under
half of 0.67 with an interval including zero, and inside the patch Fish Crow
country is higher than clear hexagons with an interval excluding zero.

Anything else is **not settled**, with each test's lean stated. Tests 4 and 5
do not enter the verdict. They say how large a leak would have to be and how
large it plausibly is.

## Controls

- **A planted answer, both ways.** Pitch dealt among the people of the patch
  and the pieces around it, then 0.67 put back either on everyone in the patch
  or only on people in its Fish Crow country, scaled so the whole patch is
  0.67 high. 200 maps each. Says how often the verdict rule reads each truth
  correctly with this many clear hexagons and checklists.
- Test 1 on 0326's borrowed calls. Expected: no contrast.

## What it would change

The Fish Crow warning on the Accents page. If not Fish Crows, the warning is
replaced by what was checked. If Fish Crows, the place comes off the page and
the map, and five places become four. If not settled, the warning stays and
says what the tests leaned toward. Either way the open item in `FUTURE.txt`
is closed or rewritten.
