# 0621 · Does BirdNET's fingerprint draw a better map than pitch?

Written before the first run, 2026-12-19.

0349 found that BirdNET's fingerprint of a recording's calls says West or
East far better than seven measures do. Ben's next question: can it improve
the map, or does it only guess a region for a new recording? Guessing a
region somebody already drew is not drawing one.

Nothing new is measured. Same recordings as 0348 and 0349, on 0331's
hexagons (105 km), with 0331's unit: one person's recordings in one hexagon
averaged into one voice.

## What "a better map" means here

Draw the map from half the recordists. Draw it again from the other half.
A map is worth having to the extent the two agree, and four things are asked
of it:

1. **It repeats.** Over hexagons with at least four voices in each half, the
   two halves' values agree (correlation).
2. **It shows more than West against East.** The same after each side's
   average (West, East, Northwest coast) is taken off its hexagons.
3. **Neighbours agree.** One half's value in a hexagon against the other
   half's average in the hexagons touching it. A flock recorded by six
   people repeats in its own hexagon and nowhere else; a region does not
   stop at a hexagon's edge.
4. **It travels with the calls.** A stranger's calls mixed into a recording
   made here must not redraw this place.

## What is drawn

Three views of the same recordings:

- **pitch**, which is the map on the site;
- **the seven measures** of 0331, conditions removed;
- **the fingerprint**: its 32 strongest directions (found without any place)
  with what each recording's conditions and BirdNET's view of its quiet gaps
  predict taken off, cross-fitted by recordist as 0326 did.

A view with more than one number needs a direction to map. In each split it
is found in the first half alone: the direction along which that half's
hexagon averages spread most. The second half is then read along it. The
second and third such directions are reported too, as how many separate maps
a view holds.

200 random splits of recordists; a recordist's voices all go to one half. The
figure reported is the average over splits, with an interval from 1,000
resamples of hexagons applied to every view at once.

## Controls

- **Recordists dealt among hexagons** of their own side: should give zero.
- **Twins where they were mixed.** For each twin, what the host's background
  added: the twin's value less its donor's own, along the first half's
  direction. Mapped by the host's hexagon in the second half, against the
  first half's map. Should be zero. Subtracting the donor's own value is
  what keeps the 500 km rule for donors from mattering.
- **Twins where they came from.** The twin's value mapped at its donor's
  hexagon. Should repeat the map about as well as real calls do.
- **The quiet gaps' own map**, by the same procedure on BirdNET's view of
  the gaps. Reported, not tested: how well a map of nothing but background
  repeats.

## Fixed before looking

**The fingerprint draws a better map** if all three hold:

- within a side (2), its first direction's agreement is higher than
  pitch's, the interval of the difference clear of zero;
- within a side, neighbours agree (3) with an interval clear of zero;
- what the host's background added does not repeat the map: interval
  including zero.

**It only guesses** if the first fails: more power for West against East and
no map inside a side that pitch does not already draw.

My guesses: across the continent pitch 0.4 to 0.5 and the fingerprint 0.8;
within a side pitch about 0.2 and the fingerprint about 0.5; background
added about zero; the quiet gaps' map 0.6 or more.

## Also written out

`map.json`: for every hexagon with eight or more voices, pitch, the
fingerprint's first three directions found on everybody, and how western the
place sounds to 0349's model when its whole state was left out of training.
Descriptive. A preview is drawn for Ben; nothing goes on the site.

## Not looked at

Borders. Whether hexagons fall into named pieces is 0344's question and its
method, and comes after this only if there is a map to cut.
