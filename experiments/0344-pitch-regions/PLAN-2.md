# 0344, second stage · Do the places the deeper cuts separate hold in each archive?

Written and committed after the planned run and one unplanned look
(`explore.py`), and before anything below was computed.

## Why a second stage

The planned rule accepted no groups at all: the first step, two groups over
one, did not clear zero (+0.015, −0.018 to 0.048). The planted control says
that rule is too blunt to read. With the West lowered by its real size, it
accepted two or more groups on 18 of 50 maps. So the rule's answer means
little here, as the plan said it might.

The unplanned look then showed where the rule trips. The first cut puts the
Pacific Northwest coast with the West, though its pitch is like the East's.
Once the coast separates, each further step improves on the last: steps four
to seven all clear zero, step eight does not. The seven-piece map is the
Pacific Northwest coast, California, the interior West, the broad East, a
mid-Atlantic and Appalachian piece (Virginia, North Carolina, Maryland, Ohio,
Tennessee, Pennsylvania), a northern piece (Quebec, Vermont, Maine, Nova
Scotia) and Florida. Its skill on left-out places is 0.054 (0.024 to 0.086),
against 0.068 for the map with no borders.

Choosing seven is a reading made after the fact, and so is ignoring the two
early steps. Everything below is therefore reported as exploratory. What
keeps it honest is that none of these has been computed for any map of more
than two pieces.

## Tests

**A. Across archives, every count.** For two to seven pieces: the map cut from
one archive and scored on the other archive's own people, both directions,
centred as in the plan. Reported for every count, not only seven.

**B. Borders of the seven-piece map.** People drawn again 500 times; a hexagon
is settled if it keeps its piece in 80% of draws.

**C. Each piece against its neighbours**, in each archive separately, people
resampled 4,000 times, as in the plan's test 4.

## What counts

A piece gets a name and an outline on the page only if at least 80% of its
hexagons are settled and its pitch differs from its neighbours' with the same
sign in both archives, each 95% interval excluding zero. A piece that fails is
drawn without an outline, as part of whatever surrounds it.

If the seven-piece map cut from one archive does not score above zero on the
other in at least one direction, no outlines are drawn at all and the page
marks only the places the plan's test 5 confirmed.
