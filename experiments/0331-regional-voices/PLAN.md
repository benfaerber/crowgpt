# 0331 · Into how many regional voices do American Crow calls fall?

Written and committed before any grouping of places was computed. Counting
recordings and people, and testing the code on made-up maps with known
answers, happened before and during the writing of this plan.

## Question

[0326](../0326-do-neighbours-sound-alike/README.md) found that crows in
California and the interior West call lower than eastern crows, using six
regions drawn by hand along lines of latitude and longitude. If the map is cut
by the calls themselves instead, how many groups does the data support, where
do their borders fall, and do they describe new places better than the hand-drawn
regions? The answer decides which groups get a name on the public page, and
which baseline a pitch rule should use.

## What has already been seen

Both halves of 0326's map are spent. 0326 scored them, and
[0330](../0330-crow-sound-map/README.md) drew every hexagon of both. So there
is no untouched half. Two things stand in for one: every score below is
measured on places left out of the fitting, and Xeno-canto recordings, which
0326 measured and never analysed, are scored once at the end.

## Data

0326's measured recordings from the Macaulay Library and a second archive,
both halves, copies removed as there: 8,759 recordings by 3,061 people. The
seven call measures have conditions removed as in 0326.

A **voice** is one person in one hexagon of 0330's equal-area grid (105 km
hexagons), averaged over that person's recordings there. Each measure is put
in units of how much people differ inside one hexagon.

## How the map is cut

Hexagons with three or more people start as groups of their own. The two
neighbouring groups whose merging loses least are joined, weighted by people
(Ward's rule), until one group is left. Only neighbours may join, so a group is
always one piece of the map. Two hexagons are neighbours if they share an
edge, or if they are two steps apart. Pieces of the map still cut off are
joined at their closest pair. Stopping the merging early gives a map of K
groups, for K from 1 to 10.

A new place belongs to the group of the nearest of those hexagons, and is
predicted to sound like that group's average.

## The test

**Left-out places.** Hexagons are tiled in fours. Tiles are dealt into ten
folds. Each person belongs to the fold holding most of their recordings. A
fold's map is cut from the voices of other folds' people in other folds'
tiles, and scored on that fold's people in that fold's tiles. Voices that are
neither are left out of that fold. This is repeated five times with different
deals.

**Skill** is one minus the squared error of the prediction over the squared
error of predicting the average of the fitting voices, summed over the seven
measures. Zero means the groups tell you nothing about a new place. Intervals
come from resampling tiles 2,000 times.

**How many groups.** K groups are accepted if they beat K − 1 groups in
skill with a 95% interval above zero. The answer is the largest K for which
every step up to it is accepted. All ten are reported, so a later jump can be
seen, but a later jump is exploratory.

**Against hand-drawn regions.** The same score for 0326's six regions, and
for its West against East (California and the interior West, against the
Midwest, South and Northeast, with the Pacific Northwest as a third group).
The data-drawn groups are called better only if the difference has a 95%
interval above zero.

**Borders or a gradient.** The same score for a map with no borders: each
place predicted from all hexagons, weighted by people and by closeness, with
the reach (150, 300, 600 or 1,200 km) chosen inside the fitting folds. If the
borderless map beats the accepted groups with an interval above zero, the
groups are a convenient cut of a gradual change and the write-up says so. If
the groups beat it, the borders are real. Otherwise it cannot be told.

**How settled the borders are.** The map is cut again on 500 resamples of
people. A hexagon is settled if it lands in the same group at least 80% of the
time. The others are drawn as border zones.

## Controls

1. **Borrowed calls.** 0326 mixed strangers' calls into each recording's own
   background. The whole test is run on those. If borrowed calls also give
   two or more groups, microphones and surroundings could be drawing the map,
   and the skill of real calls is then reported as the excess over borrowed.
2. **No geography.** People's voices are dealt at random among the places,
   200 times. Two or more groups should be accepted in about 5% of deals or
   fewer.
3. **Planted groups.** On dealt maps, a western group is planted at the size
   0326 found (0.64 of a person-to-person spread in pitch), and then a third
   group in 0326's South at 0.2, 0.3 and 0.5 of a spread, 50 maps each. The
   share of maps on which the third group is accepted says how small a
   regional voice this test can see.

Controls 2 and 3 use two deals of the folds instead of five, to keep the
running time down.

## Outside check: Xeno-canto

Scored once, after the number of groups and the map are fixed in `LOCK.md`.
Only people who appear in neither of the other archives, and only recordings
that copy none of theirs: about 52 people, 14 of them in 0326's West and 37 in
its East. Raw measures, since the set is too small to remove conditions.

- **Planned:** West minus East in pitch, using 0326's hand-drawn line, over
  person averages. 0326's audited figure is −1.28 semitones. It replicates if
  the 95% interval lies below zero.
- **Also:** the correlation between a person's pitch and the average pitch of
  the group the fixed map puts them in.

With 14 and 37 people the standard error is near 0.7 semitones, so a true gap
of 1.28 would be found about half the time. A miss will be reported as
uninformative, not as a failure to replicate.

## Names

Groups are named after the count is fixed, by the states and provinces they
cover. A name is a label for a patch of the map. It does not say the crows
there learned their voice.

## What the answer would change

- The public page shows the accepted groups, with border zones marked. If
  only one or two groups are accepted, it shows West and East and names no
  more.
- If data-drawn groups beat the hand-drawn ones, the regional baseline for
  pitch (0326's "what changed") uses them.
- If the borderless map wins, nothing should be built on borders at all, and
  a pitch baseline should be read off the smooth map.

## Limits known in advance

- A group here is a difference in average. Two regions with the same average
  and different spread, as the Pacific Northwest may be, are not separated.
- Nothing here can tell learning from body size or ancestry.
- The choice of seven measures, the hexagon size and the neighbour rule were
  made after seeing 0330's map, though before any grouping.
