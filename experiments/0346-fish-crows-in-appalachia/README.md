# 0346 · Is the high-pitched patch in Appalachia Fish Crows?

**No. But the first write-up's main argument was wrong, and its main figure
was too large. An audit caught both.**

The piece of the map from Virginia and Maryland to Ohio and Tennessee is 0.67
semitones higher than the pieces around it. All three planned tests passed,
so the planned verdict is "not Fish Crows". What stands after the audit:

- Where no observer listed a Fish Crow, the patch is still higher, by about
  **half a semitone** (0.50, 0.08 to 0.88), not the 0.69 first reported.
- It holds on outings whose checklist has no Fish Crow, and with every
  recording dropped in which BirdNET heard even a faint one.
- Calls with a Fish Crow's close harmonics can be picked out directly. They
  are **0.8% of the patch's recordings and 1.0% around it**, and without them
  the gap is 0.64 (0.48 to 0.80).
- The patch is higher at every point of its distribution, which a mixture of
  two species cannot do.

What does not stand: "Fish Crows read lower, so they would pull the patch
down." The meter reads a third of Fish Crow recordings *high*.

[Plan](PLAN.md), committed before any pitch was compared by Fish Crow
presence · [Results](results.json) · [Later checks](crosscheck.json) ·
[Audit](AUDIT.md) · [After the audit](afteraudit.json) · 2026-12-18

## What was compared

0344's sample and six-piece map as committed: 627 people in the patch and
1,407 in the two pieces it touches. The code first reproduced the published
contrast: 0.67 (0.51 to 0.84), archive A 0.73, archive B 0.65.

Three witnesses to where Fish Crows are:

- **Checklists.** 5,212 lists from 0329, written by Macaulay observers on the
  outings their recordings were made on. 4,817 are complete counts and 358
  name a Fish Crow. A hexagon is *clear* with ten or more complete lists and
  no Fish Crow on any, and *Fish Crow country* if any list names one.
- **BirdNET.** 0326 had already refused every recording with a Fish Crow at
  0.25 or more. Here every recording with one at 0.1 or more goes too.
- **Recordings filed as Fish Crow**, 107 of them, measured with the same code.

## The three planned tests

Semitones, the patch minus the pieces around it.

| Recordings kept | Both archives | A | B | People, patch and around |
|---|---:|---:|---:|---:|
| All, as published | 0.67 (0.51 to 0.84) | 0.73 (0.52 to 0.94) | 0.65 (0.37 to 0.92) | 627 and 1,407 |
| **1. Clear hexagons only** | **0.69** (0.30 to 1.06) | 0.66 (0.18 to 1.08) | 0.78 (0.03 to 1.52) | 113 and 396 |
| 1 again, without two hexagons in south Florida | 0.50 (0.08 to 0.88) | 0.50 (0.02 to 0.93) | 0.51 (−0.24 to 1.20) | 113 and 349 |
| Fish Crow country only | 0.57 (0.37 to 0.78) | 0.64 (0.38 to 0.90) | 0.53 (0.21 to 0.86) | 428 and 849 |
| **2. Outings whose list has no Fish Crow** | | **0.92** (0.56 to 1.23) | | 113 and 300 |
| **3. No Fish Crow heard at any confidence** | **0.68** (0.50 to 0.86) | 0.77 (0.56 to 0.98) | 0.58 (0.31 to 0.87) | 584 and 1,354 |

**Test 1 is about half a semitone, not 0.69.** Two hexagons around the patch
that count as clear are the Everglades and Florida's south-west coast, 48
people. Fish Crows live all over Florida, BirdNET refuses 7.4% of those
hexagons' recordings for one, and Florida is the lowest-pitched place in the
East, so they made the surroundings look lower. Without them the audit gets
0.50 (0.08 to 0.88) and this experiment's own code 0.50 (0.11 to 0.88). The
plan's rule still passes, on the pooled interval and the sign in both
archives. Archive B alone, 29 people in the patch, cannot exclude zero.

**Test 2 holds, and should be read against the right baseline.** Among
outings with any complete list the contrast is already 0.90, so taking out
the lists that name a Fish Crow changes nothing (0.90 to 0.92). One limit of
logic: the list is written by the person who filed the recording as an
American Crow, so it catches Fish Crows they knew were there, not their own
misidentification.

**Test 3 holds** as first reported.

Inside the patch, Fish Crow country is not higher than the clear hexagons:
+0.16 (−0.21 to 0.54). Whether pitch rises with the share of lists naming a
Fish Crow cannot be said: the slope is −0.09 semitones per unit share (−1.51
to 1.37) and the share only runs from 0 to 0.26. Outings that name a Fish
Crow are, if anything, lower than outings that do not: −0.43 (−1.05 to 0.18),
39 people against 113.

The patch's clear hexagons hold 113 people, most of them in Ohio (44) and
Pennsylvania (40), then Kentucky, Indiana and West Virginia.

## What Fish Crows measure like

Forty people's recordings filed as Fish Crow, calls taken from windows BirdNET
gives to Fish Crow, against 34 people's American Crow recordings from the East
in Xeno-canto, all as measured.

**Their harmonics really are much closer together**: about 330 Hz apart
against about 660 Hz. The audit confirmed it three ways that share nothing
with this experiment's meter, and from the spectra directly (one Fish Crow
call has peaks at 623, 939, 1,252, 1,576 and 1,877 Hz).

**But the meter reads them in two lumps.** Of 94 recordings:

| | Recordings | Middle reading | Against the American Crow middle (658 Hz) |
|---|---:|---:|---:|
| Read low | 64 | 348 Hz | 11.0 semitones below |
| Read high | 30 | 787 Hz (629 to 885) | 3.1 semitones above |

The high lump is the meter's mistake. It scores a comb's teeth against the
valleys halfway between them, and a comb at three times the true spacing has
every tooth on a harmonic and every valley in a real valley. On made-up calls
of known spacing ([afteraudit.json](afteraudit.json), three spectral shapes,
20 calls each):

| Harmonics apart | Meter reads |
|---|---|
| 200 Hz, 230 Hz | three times that, every time |
| 260 Hz, 285 Hz | three times that, 40% to 100% of the time |
| 300 Hz | right 70% to 100% of the time |
| 330 Hz and up | right every time |

**The meter's working floor is about 300 Hz, not the 260 Hz its range says.**
Only 2 of 928 American Crow calls are read at three times their spacing, so
this does not touch the American Crow results. It does touch anything
measured on a lower voice.

So the first write-up's table was wrong where it said pitch could not explain
the patch because the direction was wrong:

| Measure | Fish Crow minus American Crow | The patch minus around it |
|---|---:|---:|
| Pitch, person averages | −6.70 semitones (−8.32 to −5.01) | +0.67 (0.51 to 0.84) |
| Pitch, by recording | 11 below or 3 above, depending on the recording | |
| Length | 7% shorter (20% shorter to 8% longer) | 3% shorter (6% shorter to 1% longer) |
| Harmonic contrast | −1.97 dB (−3.30 to −0.64) | +0.10 dB (−0.12 to 0.31) |

The −6.70 is an average of the two lumps. A misfiled Fish Crow could move a
place either way. The harmonic contrast row is measured with the comb at the
wrong spacing in a third of the recordings and should not be leaned on. The
first write-up also gave a share of Fish Crows the patch would need for each
measure; those were ratios of differences whose intervals include zero and
are withdrawn.

Field guides call the Fish Crow's voice higher and more nasal. Nothing
measured here shows what the ear hears as higher: the loudest partial is
about a semitone higher in Fish Crow calls (1,490 against 1,405 Hz, −0.1 to
1.9) and the centre of the spectrum is the same. Nobody listened.

## What settles it

From the audit ([audit_densecalls.json](audit/audit_densecalls.json)). Every
recording of the patch and around it, 5,884 of them, was read again call by
call. A recording is flagged when most of its calls have harmonics as close
as a Fish Crow's, whichever way the meter reads them. The flag fires on 72 of
94 recordings filed as Fish Crow, on 15 of the 30 the meter reads high, and
on 0 of 90 American Crow recordings.

| | Recordings | Flagged |
|---|---:|---:|
| Patch | 1,592 | 13 (0.82%) |
| Around it | 4,292 | 42 (0.98%) |

- Patch minus around: −0.16 points (−0.80 to 0.44).
- The contrast without the flagged recordings: **0.64 (0.48 to 0.80)**.
- Of the patch's 253 recordings read at 760 Hz or more, one is flagged.
- The patch sits 0.56 to 0.93 semitones above its surroundings at the 1st,
  5th, 10th, 25th, 50th, 75th, 90th, 95th and 99th percentile of recordings.
  That is a shift of the whole distribution, not a second population mixed
  in.
- The contrast is not the meter's: on the spectrum's own spacing it is 0.74
  (0.47 to 1.01).

## How many slip through

Of the 107 recordings filed as Fish Crow, BirdNET named a Fish Crow at 0.25
or more in 101. One would have passed 0326's filter and yielded a call:
recording 99375, from 1976. **In its American Crow windows the meter reads
890 Hz**, five semitones above the American middle. It is the high lump, and
it is the kind of leak that would raise a place.

None of the 91 from Xeno-canto would have passed, and none of the 7 recorded
in 2024 or later, which BirdNET cannot have been trained on. Of the 16 older
recordings from elsewhere, which BirdNET is unlikely to have learned from, 5
are not refused for a Fish Crow, against 1 of the 91.

Fish Crows are in the patch, and the filter was removing them: 8.6% of its
recordings with a confident American Crow were refused for a Fish Crow (235
of 2,744), against 4.6% around it (320 of 6,891). Whether those 555 hold Fish
Crows was not checked; they were never cut into calls.

## Controls

- **A planted answer, both ways**, 200 maps each, pitch dealt among the people
  of the patch and around it first. With the whole patch made 0.67 high, the
  rule read "not Fish Crows" 184 times, "not settled" 16 times and never
  "Fish Crows". With only Fish Crow country made high, it read "Fish Crows"
  185 times and "not Fish Crows", backwards, 8 times. With no gap at all
  (added to the plan's two) it read "not Fish Crows" once.
- **What the control does not show** (audit). The plant ignores lists and
  detections, so only test 1 is being exercised: tests 2 and 3 keep the gap
  in 99 and 100 of 100 maps whatever is planted. It assumes the lists are
  right about place. And dealt maps have no geography: with the real
  surroundings kept, test 1 averages +0.20 where the truth is zero and the
  backwards reading rises from 6 to 11 in 100, mostly Florida again.
- **Borrowed calls in clear hexagons**: −0.04, −0.14 and +0.35 pooled, every
  interval including zero. In archive A alone the third set is +0.54 (0.03 to
  1.06), which is most of archive A's real 0.66, so this control is not
  clean.

## Later checks (not planned)

**BirdNET and the checklists, around the patch.** BirdNET refused 0.25% of
recordings for a Fish Crow in clear hexagons outside Florida (6 of 2,376),
7.4% in the two south Florida hexagons (9 of 122) and 8.4% in Fish Crow
country (286 of 3,403). This is not two independent witnesses agreeing: every
one of these recordings was analysed with BirdNET's location filter on, so it
can only name a Fish Crow where that filter expects one.

**The patch's clear hexagons are not spotless.** BirdNET refused 4.5% there
(16 of 355), against 0.25% in clear hexagons around it outside Florida.
Either BirdNET mistakes the patch's higher voices for Fish Crows more often,
or a few Fish Crows are there and unlisted. The spacing check above says few:
2 of the 221 recordings measured in those hexagons are flagged.

**Clear is a thin sample.** It rests on 7 of the patch's 46 hexagons, four of
them on 12 to 15 lists and one on two observers. A hexagon where one list in
ten names a Fish Crow would pass as clear on that many lists 21% to 28% of
the time. Asking for 20 complete lists leaves 2 hexagons and 0.84 (−0.14 to
1.62). Asking for 40 leaves one. Taking instead everyone in Ohio, Kentucky,
Indiana and West Virginia, where Fish Crows are scarce, against everything
around the patch: 0.52 (0.16 to 0.88), archive A 0.64 (0.19 to 1.04), archive
B 0.35 (−0.32 to 0.98).

**Other entries on the lists** (audit). The American/Fish Crow slash is on 6
lists, all of which also name a Fish Crow. "crow sp." is on 59, 38 of them
without one. Counting both as Fish Crows moves two hexagons from clear to
Fish Crow country, the same two in Florida, and none in the patch.

## What the audit checked

[AUDIT.md](AUDIT.md), by a separate agent with its own code and none of this
experiment's modules. Every figure in the planned tables reproduced to the
third decimal, and every count. It found the two things above that change
the reading (Florida, and the meter's two lumps), made the spacing check that
closes the question, and listed thirteen sentences of the first write-up as
wrong or overclaimed. All thirteen are corrected here.
[afteraudit.py](afteraudit.py) recomputes its three main corrections with
this experiment's own code: the Florida-free contrast, the two lumps, and the
meter on made-up calls.

It could not check: whether the 555 refused recordings hold Fish Crows; what
BirdNET would say of the 107 with its location filter on; anything by ear;
and whether a Fish Crow that BirdNET hears as an American Crow has the close
harmonics the flag looks for. The one leaked example is noisy and unflagged.

## Limits

- "Clear" means no Fish Crow on ten or more lists, not that none live there.
- The checklists cover archive A only, and 654 of its 2,007 people. 395 of
  the 5,212 lists are not complete counts.
- The flag for close harmonics was tuned on calls BirdNET recognises as Fish
  Crow and finds 77% of those recordings.
- About 1% of recordings on both sides have closely spaced calls, at the same
  rate far outside the Fish Crow's range. Most are not Fish Crows; what they
  are is open.
- Xeno-canto's Fish Crow recordings may be among those BirdNET learned from,
  which would flatter its hit rate.
- This says what the patch is not. Why crows there call higher is open.

## What changed

- **The Fish Crow warning comes off the Accents page**, replaced by what was
  checked: the half-semitone figure away from Fish Crows and the 0.8% against
  1.0% spacing check. The page does not say Fish Crows read lower.
- **The pitch meter has a floor of about 300 Hz.** It is safe for American
  Crows and wrong for anything lower. Fish Crows, ravens and any low voice
  need a fixed meter before their pitch is compared with anything. Written
  into `FUTURE.txt`, and it sent 0345 back to check the Pacific Northwest
  coast's pitch.
- The Fish Crow item in `FUTURE.txt` is closed, and the next question takes
  its place: whether the patch follows a subspecies boundary.
- Nothing in the models. 0326's Fish Crow filter stays as it is.
