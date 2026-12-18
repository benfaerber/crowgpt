# 0345 · Does how raspy a caw is change from place to place?

Written and committed before raspiness was measured in one archive at a time,
on borrowed calls by place, or on close recordings alone.

## Question

The Accents page is about pitch. In [0326](../0326-do-neighbours-sound-alike/README.md)
and [0331](../0331-regional-voices/README.md) the measure that followed place
most closely was not pitch but harmonic contrast: how many decibels the
harmonics of a caw stand above the gaps between them. A clean caw scores high
and a rough one low. Ben asked what else an accent holds besides average
pitch. So: is raspiness regional in both archives separately, in which places,
and is it a second thing or the pitch map over again?

Raspiness is also the measure a recording can fake. Distance, echo and
background noise all fill the gaps between harmonics. The tests below are
built around that.

## What has already been seen

- 0326: people within 200 km are more alike in harmonic contrast than people
  over 1,000 km apart, 0.179 (0.077 to 0.312), against 0.114 for pitch.
- 0331: place removed about 11% of the error in harmonic contrast on left-out
  tiles, both archives pooled. Its three-piece cut gave the Pacific Northwest
  coast "much weaker harmonics", and its unsettled two-piece cut gave a patch
  from New York to the Carolinas "stronger harmonics".
- 0330 drew a raspiness layer of every hexagon, both archives pooled, and it
  was looked at.

So every pooled picture is spent. Not looked at: any of this within one
archive, on borrowed calls place by place, on close recordings alone, or with
pitch removed.

## Data

0331's recordings unchanged: 8,759 recordings by 3,061 people from the
Macaulay Library (archive A) and a second archive (B). Harmonic contrast with
season, hour, file format, noise and signal level removed as in 0326, one
value per person and hexagon. Reported in decibels and in units of how much
people differ inside one hexagon.

## Tests

**1. The whole map, across archives.** The borderless map (reach 300 km, as
0344) is drawn from one archive and scored on the other archive's people who
appear only there, centred on the scored archive's own average. Both
directions, tiles resampled 2,000 times. Skill is one minus squared error over
the error of guessing the average.

**2. Places.** The places the page already names, which were chosen on pitch:
West against East; the Pacific Northwest coast against the West and against
the East; Florida, the far Northeast and the inland Southeast each against the
rest of the East (0344's state lists); the Appalachian piece of 0344's
six-piece map against the pieces it touches. One average per person, people
resampled 4,000 times, in each archive and pooled.

**3. Borrowed calls.** Tests 1 and 2 on 0326's three sets of borrowed calls:
strangers' calls from over 500 km away mixed into each recording's own
background. They carry the background and no local crow.

**4. Close recordings.** Tests 1 and 2 again on the half of each archive's
recordings whose calls stand furthest above the noise floor. If distance and
echo make the map, it should fade here.

**5. Is it pitch again?** Harmonic contrast with what pitch, the two pitch
changes and length predict removed (a line fitted within each archive, tested
on other people), then tests 1 and 2. The reverse for pitch: the three pitch
contrasts of 0344 with harmonic contrast removed. Also the correlation between
the two measures across people inside one hexagon, and between the two maps.

**6. Xeno-canto.** People found only in Xeno-canto, as in 0331's outside
check. Their harmonic contrast as measured (no conditions can be removed
there) against what the map drawn from A and B predicts for their hexagon:
correlation, people resampled. Looser than the rest, and not part of the bar.

## What counts

**Raspiness is regional** if test 1's interval is above zero in both
directions, borrowed calls give no such skill (interval including zero, or
under a third of the real skill, in every set and direction), and the pooled
close-recordings map keeps an interval above zero on left-out tiles.

A **place holds** as in 0344: same sign in both archives with both intervals
excluding zero, and no such contrast on borrowed calls. It is **robust** if it
also keeps its sign with a pooled interval excluding zero on close recordings.

Raspiness is **a second thing** if test 1 still passes after pitch is removed.
If it does not, the page keeps to pitch and says raspiness adds nothing.

## Controls

- **No geography.** Harmonic contrast dealt among people within each archive,
  200 maps through test 1. Expected: about 2.5% pass in a given direction and
  almost none in both.
- **A planted map.** On dealt maps, the West made rougher by the size seen
  pooled in 0331, 50 maps. Says whether test 1 could see it.
- The same code first reproduces 0344's pitch result across archives
  (0.0712 and 0.0322 for the borderless map) before it is run on harmonics.

## What it would change

If raspiness is regional and a second thing, the Accents page gains it: a
second layer on the map and the places that hold. If it is regional but not
separate from pitch, one sentence. If it fails the borrowed-calls or
close-recordings bar, nothing on the page, and 0330's raspiness layer gets a
warning.

## Added before the first run on harmonics

The code reproduced 0344's pitch scores across archives (0.0712 and 0.0322).
That showed something about the bar that the plan had not taken in: pitch
itself clears test 1 only one way. Drawn from A and scored on B its interval
is above zero. Drawn from the smaller archive B and scored on A it is −0.03
to 0.08. So "above zero in both directions" is stricter than anything the
page's pitch claims passed.

The bar stays as written. If harmonics pass from A to B only, the result is
reported as *regional as far as the larger archive can show*, the verdict
"regional" is not given, and the places of test 2, which need no map drawn
from the small archive, carry the answer archive by archive. Pitch's own
scores are printed beside every harmonic one.
