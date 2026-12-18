# 0344 · On pitch alone, how many regional groups do American Crow calls fall into?

Written and committed before any cut of the map on pitch alone was computed,
and before any pitch contrast was measured in one archive at a time.

## Question

[0331](../0331-regional-voices/README.md) cut the map on seven measures of the
call at once and accepted two groups, West and East. The public page draws
pitch, and on that map Florida and New England sit lower than the rest of the
East while both are filed under the eastern voice. Ben asked why. So: scored on
pitch alone, how many groups does the map support, and does each one sound
different from its neighbours in both archives separately? The answer decides
which groups get a name and an outline on the page.

## What has already been seen

- Everything in 0331, including its smoothed pitch map of every hexagon.
- Three contrasts, measured on both archives pooled after looking at that map,
  each against the rest of the East, one average per person:
  Florida −0.67 semitones (−0.92 to −0.43, 229 people), New England with the
  Maritimes and Quebec −0.66 (−0.88 to −0.44, 447), and Georgia, the Carolinas,
  Alabama and Tennessee +0.76 (0.53 to 0.99, 269).

So those three places were picked by eye, and their pooled sizes are spent.
What has not been looked at: any grouping of places by pitch alone, and any of
these contrasts within one archive or on borrowed calls.

## Data

0331's recordings and voices unchanged: 8,759 recordings by 3,061 people from
the Macaulay Library and a second archive (6,442 and 2,317 recordings; 2,007
and 1,150 people, 96 of them in both). Pitch only, with conditions removed as
in 0326, in units of how much people differ inside one hexagon.

## How the map is cut

0331's second cut, the one that kept its borders: each hexagon with three or
more people starts from the borderless map's value there (reach 300 km), and
neighbouring groups are joined by Ward's rule, weighted by people, so a group
is always one piece of the map. This cut was chosen because of how 0331 came
out. It is not a fresh choice, and nothing else about it is tuned here.

## Tests

**1. How many groups.** As in 0331: tiles of four hexagons dealt into ten
folds, five deals, a fold's map cut without that fold's tiles or people and
scored on them. Skill is one minus squared error over the squared error of
guessing the fitting average. K groups are accepted while K beats K − 1 with a
95% interval above zero (2,000 resamples of tiles). Rivals scored the same
way: the borderless map, six hand-drawn regions, and hand-drawn West, East and
Pacific Northwest.

**2. Borders.** People drawn again 500 times. A hexagon is settled if it stays
in its group in 80% of draws.

**3. Across archives.** The accepted map, and each smaller one, is cut from one
archive's recordings and scored on the other archive's people who appear only
there, with the prediction centred on the scored archive's own average, so
only differences between places are tested. Both directions. Intervals from
resampling tiles. This is the nearest thing to an untouched half: different
recordists, a different archive, and no grouping has been tried on either.

**4. Each group against its neighbours.** For every group of the accepted map
(cut from both archives pooled), its average pitch minus the average of the
groups it touches, in each archive separately, people resampled 4,000 times.

**5. The three places picked by eye.** Each contrast above, measured in each
archive separately, and on 0326's borrowed calls (strangers' calls mixed into
each recording's own background), which carry the recording conditions and no
local crow.

## What counts

A group is **named** on the page only if all of these hold: it is in the
accepted map; at least 80% of its hexagons are settled; and its pitch differs
from its neighbours' with the same sign in both archives, each 95% interval
excluding zero.

A place picked by eye **holds** if its contrast has the same sign in both
archives with both intervals excluding zero, and the borrowed calls show no
such contrast (interval including zero, or the opposite sign). If it holds
without being one of the accepted groups, the page may say that place sounds
lower or higher. It does not get a group.

## Controls

- **Borrowed calls** through test 1, three sets. Expected: one group.
- **No geography**: pitch dealt among voices, 200 maps. Expected: almost none
  accept two groups.
- **A planted Florida**: on dealt maps, the West lowered by 0.64 spreads as in
  0331 and Florida's voices lowered by 0.32 spreads, the size seen above.
  50 maps. This says whether test 1 could find a Florida of that size. If it
  rarely does, a missing Florida group in test 1 means little, and tests 4 and
  5 carry the answer.

## What it would change

The number and names of the groups on `promo/accents.html` and the outlines on
its map. If only West and East are accepted, the page keeps two voices and says
what test 5 found about Florida and New England in a sentence.
