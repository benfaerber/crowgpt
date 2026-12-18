# 0346 · Is the high-pitched patch in Appalachia Fish Crows?

**No.** The piece of the map from Virginia and Maryland to Ohio and Tennessee
is 0.67 semitones higher than the pieces around it, and it stays that high
where no observer listed a Fish Crow, on outings whose checklist has none, and
with every recording dropped in which BirdNET heard even a faint one. All
three planned tests passed, so the planned verdict is "not Fish Crows".

A fourth result makes the worry moot. On this experiment's pitch measure,
known Fish Crow calls read about 6.7 semitones *lower* than American Crow
calls, not higher. Fish Crows filed under the wrong name would pull the patch
down.

[Plan](PLAN.md), committed before any pitch was compared by Fish Crow
presence · [Results](results.json) · [Later checks](crosscheck.json) ·
2026-12-18

## What was compared

0344's sample and six-piece map as committed: 627 people in the patch and
1,407 in the two pieces it touches. The code first reproduced the published
contrast: 0.67 (0.51 to 0.84), archive A 0.73, archive B 0.65.

Three witnesses to where Fish Crows are:

- **Checklists.** 5,212 lists from 0329, each the full count of what a
  Macaulay observer saw on the outing a recording was made on. 4,817 are
  complete and 358 name a Fish Crow. A hexagon is *clear* with ten or more
  complete lists and no Fish Crow on any, and *Fish Crow country* if any list
  names one.
- **BirdNET.** 0326 had already refused every recording with a Fish Crow at
  0.25 or more. Here every recording with one at 0.1 or more goes too.
- **Recordings filed as Fish Crow**, 107 of them, measured with the same code.

## The three planned tests

Semitones, the patch minus the pieces around it.

| Recordings kept | Both archives | A | B | People, patch and around |
|---|---:|---:|---:|---:|
| All, as published | 0.67 (0.51 to 0.84) | 0.73 (0.52 to 0.94) | 0.65 (0.37 to 0.92) | 627 and 1,407 |
| **1. Clear hexagons only** | **0.69** (0.30 to 1.06) | 0.66 (0.18 to 1.08) | 0.78 (0.03 to 1.52) | 113 and 396 |
| Fish Crow country only | 0.57 (0.37 to 0.78) | 0.64 (0.38 to 0.90) | 0.53 (0.21 to 0.86) | 428 and 849 |
| **2. Outings whose list has no Fish Crow** | | **0.92** (0.56 to 1.23) | | 113 and 300 |
| **3. No Fish Crow heard at any confidence** | **0.68** (0.50 to 0.86) | 0.77 (0.56 to 0.98) | 0.58 (0.31 to 0.87) | 584 and 1,354 |

Inside the patch, Fish Crow country is not higher than the clear hexagons:
+0.16 (−0.21 to 0.54). Pitch does not rise with the share of lists naming a
Fish Crow: −0.09 semitones per unit share (−1.51 to 1.37), across 484 people.
Outings that name a Fish Crow are, if anything, lower than outings that do
not: −0.43 (−1.05 to 0.18), 39 people against 113.

The patch's clear hexagons hold 113 people, most of them in Ohio (44) and
Pennsylvania (40), then Kentucky, Indiana and West Virginia.

## What Fish Crows measure like

Forty people's recordings filed as Fish Crow, calls taken from windows BirdNET
gives to Fish Crow, against 34 people's American Crow recordings from the East
in Xeno-canto, all as measured.

| Measure | Fish Crow minus American Crow | The patch minus around it | Share of Fish Crows the patch would need |
|---|---:|---:|---:|
| Pitch | −6.70 semitones (−8.32 to −5.01) | +0.67 (0.51 to 0.84) | impossible: wrong direction |
| Length | 7% shorter (20% shorter to 8% longer) | 3% shorter (6% shorter to 1% longer) | 39% |
| Harmonic contrast | −1.97 dB (−3.30 to −0.64) | +0.10 dB (−0.12 to 0.31) | impossible: wrong direction |

The middle Fish Crow person reads 405 Hz and the middle American Crow person
658 Hz. Thirty-one of the forty Fish Crow people read below every American
Crow person. Five read above the American middle, at about 700 Hz, which is
one semitone above the East's average: for those to lift the patch by 0.67,
most of the patch would have to be Fish Crows.

Field guides call the Fish Crow's voice higher and more nasal. The measure
here is the spacing between harmonics, and a nasal call packs its harmonics
closer. So "higher" to the ear and "lower" on this measure can both be true.
Nobody listened.

## How many slip through

Of the 107 recordings filed as Fish Crow, BirdNET named a Fish Crow at 0.25
or more in 101. One would have passed 0326's filter and yielded a call. None
of the 91 from Xeno-canto would have, and none of the 7 recorded in 2024 or
later, which BirdNET cannot have been trained on. The one that passed is
among 16 older recordings, heard here for the first time and without the
location filter the sample had.

Fish Crows are in the patch, and the filter was removing them: 8.6% of its
recordings with a confident American Crow were refused for a Fish Crow (235
of 2,744), against 4.6% around it (320 of 6,891).

## Controls

- **A planted answer, both ways**, 200 maps each, pitch dealt among the people
  of the patch and around it first. With the whole patch made 0.67 high, the
  rule read "not Fish Crows" 184 times, "not settled" 16 times and never
  "Fish Crows". With only Fish Crow country made high, it read "Fish Crows"
  185 times and "not Fish Crows", backwards, 8 times. With no gap at all
  (added to the plan's two) it read "not Fish Crows" once.
- **Borrowed calls in clear hexagons**: −0.04, −0.14 and +0.35, every
  interval including zero.

## Later checks (not planned)

**The two witnesses agree.** Around the patch, BirdNET refused 0.6% of
recordings for a Fish Crow in clear hexagons (15 of 2,498) and 8.4% in Fish
Crow country (286 of 3,403).

**But the patch's clear hexagons are not spotless.** BirdNET refused 4.5%
there (16 of 355), against 9.7% in the patch's Fish Crow country. Either
BirdNET mistakes the patch's higher voices for Fish Crows more often, or a few
Fish Crows are there and unlisted.

**Clear is a thin sample.** It rests on 7 of the patch's 46 hexagons. Asking
for 20 complete lists leaves 2 hexagons and 0.84 (−0.14 to 1.62). Asking for
40 leaves one. Taking instead everyone in Ohio, Kentucky, Indiana and West
Virginia, where Fish Crows are scarce, against everything around the patch:
0.52 (0.16 to 0.88), archive A 0.64 (0.19 to 1.04), archive B 0.35 (−0.32 to
0.98).

## Limits

- "Clear" means no Fish Crow on ten or more lists, not that none live there.
  One hexagon in Florida counts as clear around the patch, and Fish Crows
  live all over Florida.
- The checklists cover archive A only, and 654 of its 2,007 people.
- The Fish Crows measured are the ones BirdNET recognises. One that BirdNET
  hears as an American Crow might measure differently, and one in 107 did get
  through.
- Xeno-canto's Fish Crow recordings may be among those BirdNET learned from,
  which would flatter its hit rate. The seven it cannot have seen are too few
  to say.
- This says what the patch is not. Why crows there call higher is open.

## What changed

- **The Fish Crow warning comes off the Accents page**, replaced by one line
  on what was checked.
- **The page no longer says Fish Crows "call higher"** as a reason for doubt.
  On the measure the page uses they read lower.
- The open item in `FUTURE.txt` is closed, and the next question takes its
  place: whether the patch follows a subspecies boundary.
- Nothing in the models. 0326's Fish Crow filter stays as it is.
