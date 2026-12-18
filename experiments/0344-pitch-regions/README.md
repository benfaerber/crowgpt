# 0344 · On pitch alone, how many regional groups do American Crow calls fall into?

**None that has a border. Five places differ from their surroundings, and each
does so in both archives measured separately.** The planned rule accepted one
group, which is no grouping at all, and a planted control showed the rule was
too blunt to count groups. A map with no borders predicts a new place better
than any set of borders. What survives is narrower than a dialect map and
firmer than nothing: named places with no lines between them, and the rest of
the East as the level they differ from.

**Florida is not like the rest of the East.** Its recordists are 0.65
semitones lower (95% interval 0.43 to 0.88, 229 people), in archive A
(−0.69) and in archive B (−0.62). 0331 filed it under one eastern voice
because that cut used seven measures at once and only two groups passed. This
is the answer to the question that started the experiment.

**Added 2026-12-18: the coast's pitch does not hold up.** Of the five places,
four hold on four other estimates of pitch (the West, Florida, the far
Northeast and Appalachia, and the inland Southeast with them). The Pacific
Northwest coast does not. Its 1.35 semitones above the West is what the pitch
meter reads, and a second estimate of harmonic spacing puts it level with the
West (−0.3 to +0.2). On the coast the two estimates agree on only half the
calls. See [0345, "The coast's pitch"](../0345-regional-raspiness/README.md).
Every coast figure below is the meter's and should be read with that doubt.

[Plan](PLAN.md) · [Second-stage plan](PLAN-2.md) · [Results](results.json) ·
[Unplanned look](exploratory.json) · [Seven pieces](second.json) ·
[Six pieces](second-6.json) · [Coast on the hand-drawn regions](handdrawn.json) ·
[Audit](audit/) · 2026-12-17

## What was planned, and what it gave

8,759 recordings by 3,061 people, as 3,829 voices (one person in one 105 km
hexagon). Pitch only, in semitones; its spread within a hexagon is 2.07
semitones. Archive A has 6,442 recordings by 2,007 people and archive B
2,317 by 1,150; 96 people are in both. Each map was fitted without a tile of
four hexagons and the people who live there, then scored on them.

| Map | Skill on left-out places |
|---|---:|
| **No borders** | **0.068** (0.040 to 0.098) |
| Cut by pitch, 2 groups | 0.015 (−0.018 to 0.048) |
| Cut by pitch, 4 groups | 0.030 (−0.002 to 0.064) |
| Cut by pitch, 5 groups | 0.043 (0.015 to 0.073) |
| Cut by pitch, 6 groups | 0.050 (0.020 to 0.081) |
| Cut by pitch, 7 groups | 0.054 (0.024 to 0.086) |
| Cut by pitch, 8 to 10 groups | 0.055 to 0.057 |
| Hand-drawn West, East and Pacific Northwest (0326) | 0.046 (0.020 to 0.077) |
| Six hand-drawn regions (0326) | 0.040 (0.013 to 0.072) |

The rule was to stop at the first step that fails. Two groups beyond one is
+0.015 (−0.018 to 0.048), so **one group is accepted**. The steps to four,
five, six and seven groups each clear zero on their own, which the rule never
reaches. No borders beats six hand-drawn regions by 0.028 (0.008 to 0.048).

The two-group map, had it been accepted, is the West with the Pacific
Northwest (923 people, 626 Hz) against the East (2,257, 653 Hz): −0.73
semitones, −0.74 in archive A and −0.76 in B. A cut drawn from one archive
and scored on the other's own people: two groups 0.022 both ways, neither
clear of zero.

## The rule is too blunt to read

| Control | Result |
|---|---|
| Borrowed calls (another person's call at each place) | 1 group, skill within 0.0002 of zero or below it in all three sets |
| No geography (200 dealt maps) | 2 of 200 accept two groups |
| Planted: the West lowered by 0.64 spreads, Florida by 0.32 (50 maps) | 1 group accepted on 32, two or more on 18 |
| Planted Florida is a group of the accepted map | 8 of 50 |
| The cut itself separates planted Florida by four groups | 44 of 50 |

The rule rarely invents a group and usually misses one. A West lowered by
1.33 semitones, a little more than the real one, went unaccepted on 32 of 50
maps. The cut was not the problem: its first cut was the lowered West with the
coast on all 50. The step from one group to two is about 0.022 and its
interval about ±0.025, so the step fails on width, and nothing after it is
tested. These maps were scored with two deals of the tiles to save time;
the audit replayed them with the plan's five and the rule missed 39 of 50
([audit/plantedcheck.json](audit/plantedcheck.json)). So "one group" is not
evidence that pitch is flat.

## Places picked by eye, tested as the plan said

Three places were picked from 0331's map before this plan was written and
declared in it. Each was compared with the rest of the East, per-person
means, conditions removed, in each archive.

| Place | People | Both | Archive A | Archive B | Borrowed calls |
|---|---:|---:|---:|---:|---|
| Florida | 229 | −0.65 (−0.88 to −0.43) | −0.69 (−0.96 to −0.42) | −0.62 (−1.06 to −0.18) | +0.12 to +0.26 |
| New England, the Maritimes and Quebec | 435 | −0.64 (−0.86 to −0.42) | −0.66 (−0.96 to −0.38) | −0.55 (−0.86 to −0.24) | +0.04 to +0.24 |
| Georgia, the Carolinas, Alabama and Tennessee | 262 | +0.72 (0.49 to 0.95) | +0.82 (0.51 to 1.11) | +0.61 (0.27 to 0.95) | −0.12 to −0.04 |

All three hold by the plan's rule: same sign in both archives, intervals clear
of zero, and no such contrast in borrowed calls. By the same rule they do not
get a group, only the statement that the place sounds lower or higher.

The borrowed-calls column is weaker than it looks. A borrowed call comes from
more than 500 km away, so a low place borrows from higher ones: the donors'
own pitch is +0.15 for Florida before any background touches it. The audit's
paired version (the same borrowed call in this background, minus in its own
recording) gives −0.02, +0.03 and −0.13 for Florida, so backgrounds explain at
most about 0.1 of the 0.65.

PLAN.md gave 447 and 269 people for the second and third places. Those were
sums of per-state counts, which count a person twice if they recorded in two
of the states. Counted once each they are 435 and 262, as tested.

## Second stage, not in the first plan

Written after the result above ([PLAN-2.md](PLAN-2.md)). The cut is taken to
seven pieces, each tested for settled borders (500 redraws of the people) and
against its neighbours in each archive. A six-piece run was added after seeing
the seven; it is the less planned of the two.

Order in which deeper cuts separate places: the Pacific Northwest coast from
the rest of the West (3), an Appalachian and mid-Atlantic piece (4), a
northern piece from Quebec to Nova Scotia (5), Florida (6), California from
the interior West (7).

A cut from one archive scored on the other's own people:

| Groups | From A, scored on B | From B, scored on A |
|---|---:|---:|
| 3 | 0.032 (0.005 to 0.062) | 0.027 (−0.010 to 0.065) |
| 4 | 0.039 (0.009 to 0.075) | 0.042 (0.007 to 0.080) |
| 5 | 0.048 (0.015 to 0.084) | 0.054 (0.024 to 0.083) |
| 6 | 0.058 (0.024 to 0.094) | 0.053 (0.022 to 0.084) |
| 7 | 0.054 (0.019 to 0.090) | 0.053 (0.020 to 0.086) |
| No borders | 0.071 (0.038 to 0.104) | 0.032 (−0.037 to 0.079) |

Six pieces, each against the pieces it touches (semitones):

| Piece | People | Pitch | Hexagons settled | Archive A | Archive B | Both |
|---|---:|---:|---:|---:|---:|---:|
| Pacific Northwest coast | 317 | 654 Hz | 52% | +1.25 (0.80 to 1.67) | +1.11 (0.38 to 1.80) | +1.19 |
| The West | 646 | 613 Hz | 63% | −1.20 (−1.45 to −0.95) | −1.13 (−1.46 to −0.78) | −1.16 |
| The broad East | 1,203 | 654 Hz | 35% | +0.03 (−0.16 to 0.23) | +0.06 (−0.18 to 0.31) | +0.06 (−0.10 to 0.22) |
| **Appalachia and the mid-Atlantic** | 627 | 675 Hz | **81%** | +0.73 (0.51 to 0.94) | +0.65 (0.39 to 0.90) | +0.67 (0.50 to 0.85) |
| Quebec to Nova Scotia | 336 | 625 Hz | 0% | −0.73 | −0.71 | −0.77 |
| Florida | 233 | 629 Hz | 50% | −0.86 (−1.12 to −0.59) | −1.05 (−1.59 to −0.54) | −0.91 |

Five of the six pieces differ from their neighbours with the same sign in
both archives. The broad East does not: it is the level the others differ
from. `second-6.json` has it at +0.46, which the audit traced to one edge the
cut's graph adds between two sparse hexagons 481 km apart, making the West its
neighbour. The row above is the audit's, against the three pieces the broad
East borders. The West's row carries the same edge; against the coast alone it
is −1.19.

By the plan's bar (80% of hexagons kept when the people are redrawn) only the
Appalachian and mid-Atlantic piece is named, at six pieces and at seven (91%).
That is thinner than it reads:

- 81% is 35 of 43 hexagons. Over eight seeds the share runs from 77% to 86%
  and one seed fails the bar. At seven pieces it always passes, and Quebec to
  Nova Scotia passes on 3 seeds of 8.
- The measure asks whether a piece keeps its hexagons, not whether it grows.
  Over 400 redraws the Appalachian piece keeps its core and is a median 1.37
  times its size. By overlap of the whole outline the West (0.89), the coast
  (0.84) and Florida (0.78) hold their shape better than Appalachia (0.67).

So no piece has a border worth drawing, the named one included. A hexagon
keeps its piece on 76% of redraws at six pieces and 75% at seven. At seven,
California against the coast and the interior West together fails in archive
B (−0.42, −0.97 to 0.15).

The per-archive test is easier to pass than it looks, because the pieces were
chosen by a cut of both archives pooled. On 200 maps with no geography, 97 of
1,200 pieces (8%) pass it. The real pieces are well clear of those: only 8
null pieces clear zero by as much as the weakest real one. Off the sample that
drew them, pooled:

| Piece | Above | Drawn without the people tested | Drawn from A, tested on B only | Drawn from B, tested on A only |
|---|---:|---:|---:|---:|
| Appalachia and the mid-Atlantic | +0.67 | +0.75 | +0.33 (0.03 to 0.63) | +0.74 (0.53 to 0.95) |
| Pacific Northwest coast | +1.19 | +1.15 | +0.98 | +1.22 |
| Florida | −0.91 | −0.83 | −1.72 (23 people) | −1.14 |
| Quebec to Nova Scotia | −0.77 | −0.49 | −0.72 | −0.44 (−0.96 to 0.05) |

Quebec to Nova Scotia is the soft one. The far Northeast of the planned test
is a list of states, not this piece, and is not affected.

The page lights 0326's hand-drawn regions for the coast and the West, which
are slightly different people from the cut's pieces. Measured on those
([handdrawn.json](handdrawn.json), added after the audit), the coast is
**+1.35** above the West (0.95 to 1.73; A +1.37, B +1.37; 315 against 652
people).

## What this does not show

- **Dialect areas.** The differences are real in both archives; the lines
  between them are not settled, and the borderless map predicts left-out
  places best. Across archives that holds from A to B only: from B to A the
  borderless map is 0.032 (−0.037 to 0.079), under the four to seven piece
  cuts, at a fixed 300 km reach. 0331's audit found that the borderless map's
  lead there came from fitting voices within about 100 km of the left-out
  ones, and that too few recordists live near the West–East line to tell a
  sharp edge from a slope. The same map is used here and neither check was
  rerun on pitch alone, so "no borders" means no line is worth drawing, not
  that the change is gradual.
- **Places predicted in advance.** Every place here was seen in the data
  before it was tested. Finding it again in each archive separately is the
  check, and it is weaker than a prediction.
- **That the higher Appalachian pitch is American Crows.** Fish Crows live
  across that area and are usually described as higher and more nasal. Nothing
  here tests how many are filed as American Crows. It would not explain
  Florida, where Fish Crows are also common and the pitch is lower.
- **That pitch is learned.** Body size, habitat and recording habits all vary
  by place and none is separated here.

## What the audit checked

A separate agent recomputed the three planned contrasts and the Appalachian
row with no shared code and matched them to within 0.02 on interval ends;
every figure here matches its JSON. Its scripts and outputs are in
[audit/](audit/). What it changed is written in above: five places and not
six, the coast figure for the page, the mechanism of the planted control, the
borrowed-calls column, and how little "settled" means. What it cleared:

- **The same people in both archives.** 96 people are in both and were counted
  in both rows. Without them Florida is −0.64 in A and −0.65 in B, and every
  piece still passes.
- **"Conditions removed".** Fitted without Florida or its people, Florida is
  −0.72 in A and −0.60 in B. The removal neither makes the gap nor hides one.
- **The archives' own levels.** B reads 0.20 semitones above A in the same
  hexagons. The per-archive rows are within one archive, and archive mix is
  worth under 0.02 semitones in any place's pooled figure.
- **The 5% across archives** reruns exactly. With the two-archive people also
  kept out of the fitting it is 3.6% from B to A and 5.8% from A to B.

## What changed

- **The Accents page names places, not voices, and draws no borders.** Its map
  lights up the hexagons of whichever place is pointed at: the West, the
  Pacific Northwest coast, Florida, the far Northeast, Appalachia and the
  mid-Atlantic, and the rest of the East. `promo/tools/build_accents.py` reads
  `map-6.json` and `second-6.json`.
- **The page's coast figure is 1.35, not 1.19,** after the audit: it now
  describes the regions the map lights.
- **0331's "two voices" stands for seven measures and is not the last word on
  pitch.** On pitch alone the East is not one thing.
- **The stop-at-first-failure rule is retired for counting groups.** It missed
  a planted West on 32 of 50 maps. The next experiment of this kind tests each
  candidate place across archives instead.
- **Open, in FUTURE.txt:** whether Fish Crows explain the Appalachian piece,
  and a prediction made before looking, for instance on next year's
  recordings.
