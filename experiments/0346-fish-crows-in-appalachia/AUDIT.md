# Audit of 0346 · Is the high-pitched patch in Appalachia Fish Crows?

2026-12-18. Independent code in [`audit/`](audit/), none of it importing 0346's
own modules. It reads the cached tables of 0331 and 0344 as plain pickles and
uses 0326's cutter and meter where the point is to look at the same calls.

## Verdict

**"Not Fish Crows" survives, but not for the reason the README leads with.**

- Claims 1 to 3 reproduce to the third decimal. Claims 2 and 3 are solid.
  Claim 1 passes the plan's rule but is propped up: its 0.69 falls to 0.50
  (0.08 to 0.88) once two south-Florida hexagons stop counting as clear.
- Claim 4 is half right. Fish Crow calls really do have their harmonics much
  closer together (about 330 Hz against about 660 Hz). But the meter misreads
  a third of Fish Crow recordings at **three times** the spacing, which puts
  them 3 semitones *above* American Crows. "Misfiled Fish Crows would pull the
  patch down" is not safe, and the one recording that did slip through the
  filter reads 890 Hz, not low.
- What closes the question is a check the experiment did not make. Calls with
  Fish Crow spacing can be picked out whichever way the meter reads them, and
  they are 0.8% of the patch's recordings against 1.0% around it. Dropping
  them leaves 0.64 (0.48 to 0.80). The patch is higher at every point of its
  distribution, which a mixture cannot do.

## A. The three planned tests, recomputed

Own projection, own hexagon search (8,759 of 8,759 recordings land in the
cached hexagon), own reading of every checklist, own person-level contrast,
own bootstrap of 4,000 draws. [`audit_recompute.json`](audit/audit_recompute.json)

| | README | Audit |
|---|---|---|
| Published | 0.674 (0.507 to 0.844) | 0.674 (0.500 to 0.842) |
| 1. Clear hexagons, both | 0.691 (0.302 to 1.057) | 0.691 (0.296 to 1.069) |
| 1. Archive A | 0.655 (0.176 to 1.077) | 0.655 (0.197 to 1.074) |
| 1. Archive B | 0.780 (0.034 to 1.525) | 0.780 (0.039 to 1.512) |
| Fish Crow country only | 0.573 (0.367 to 0.778) | 0.573 (0.363 to 0.783) |
| Inside the patch, country minus clear | 0.157 (−0.209 to 0.538) | 0.157 (−0.206 to 0.539) |
| 2. Outings naming none, A | 0.915 (0.558 to 1.228) | 0.915 (0.573 to 1.220) |
| 3. None heard, both | 0.680 (0.503 to 0.859) | 0.680 (0.501 to 0.848) |
| 3. Archive A | 0.769 (0.555 to 0.981) | 0.769 (0.555 to 0.982) |
| 3. Archive B | 0.584 (0.312 to 0.869) | 0.584 (0.310 to 0.858) |

Every count matches: 5,212 lists, 4,817 complete, 358 naming a Fish Crow, 7 and
21 clear hexagons, 113 and 396 people, 113 and 300, 584 and 1,354, 163 and 245
recordings dropped for test 3. The same holds on pitch as measured and with a
person's recordings averaged directly. Archive B's lower bound in test 1 stays
above zero across ten seeds (0.02 to 0.08). The later checks reproduce too
(0.84 at twenty lists, 0.52 for the inland states, slope −0.09).

Claim 5 also reproduces, with BirdNET run again on the 16 recordings that had
no stored detections: 101 of 107 named at 0.25 or more, one passing.

## B. The Fish Crow pitch surprise

[`audit_fishpitch.json`](audit/audit_fishpitch.json),
[`audit_synthetic.json`](audit/audit_synthetic.json),
[`audit_densecalls.json`](audit/audit_densecalls.json)

**Same calls.** The 94 measured recordings were found again from the audio and
give the cached pitch to 0.0000 semitones. 704 calls, 6 a recording in the
middle, 11 recordings with one call. Only 19 of the 704 events have their
loudest partial outside 800 to 2,200 Hz, where neither crow puts it, and two
recordings are mostly another bird's whistles. They are crow calls.

**The spacing is real.** Three estimates that share nothing with 0326's comb,
on the same frames, one value per person, Fish Crow minus American Crow:

| Estimate | Fish Crow | American Crow | Gap, semitones |
|---|---:|---:|---:|
| 0326's meter | 405 Hz | 658 Hz | −6.70 (−8.32 to −5.08) |
| Period of the log spectrum, 500 to 4,000 Hz | 364 Hz | 702 Hz | −9.03 (−10.70 to −7.19) |
| Gap between neighbouring spectral peaks | 349 Hz | 510 Hz | −6.65 (−8.83 to −4.59) |
| YIN on the wave above 400 Hz | 507 Hz | 681 Hz | −5.02 (−6.49 to −3.58) |

Hz is the middle person, the gap is between the two averages.

Spectra say the same thing plainly. One Fish Crow call has peaks at 623, 939,
1,252, 1,576 and 1,877 Hz, every multiple of 313. Another has them at 578,
873, 1,168, 1,465 and 1,770, every multiple of 295, and the meter reads it as
869 Hz. American Crow calls show 673, 1,346, 2,019, 2,692 with nothing
between. Of the Fish Crow calls whose spectrum could be read, 92% have
partials under 450 Hz apart (middle half 306 to 364 Hz).

It is not a voice at twice the spacing with a subharmonic under it. That
would leave even multiples of the spacing well above odd ones. In the 367 Fish
Crow calls the meter reads under 450 Hz with the spectrum agreeing, even
multiples are 0.1 dB *below* odd ones in the middle (−2.7 to +2.8 dB from the
10th to the 90th), and 2 calls in 367 have them 6 dB above. The comparison group is fair: Xeno-canto's 34
eastern people read 586, 658 and 723 Hz at the 10th, 50th and 90th, and the
sample's own 2,262 eastern people 570, 658 and 749.

**But the meter reads Fish Crows in two lumps.** 64 of the 94 recordings read
under 600 Hz (middle 348 Hz, 11.0 semitones below the American middle). The
other 30 read 629 to 885 Hz (middle 787 Hz, 3.1 semitones *above*). 29 of 94
are above the American middle. Fifteen of the forty people have a recording in
the high lump, ten have recordings in both. Averaging people hides this.

The high lump is the meter's mistake, not a second kind of call. A comb scores
teeth against the valleys halfway between them, so a comb at three times the
true spacing has every tooth on a harmonic and every valley in a real valley.
With few teeth in the loud part of the spectrum it wins. On made-up calls of
known spacing the meter reads 200, 230, 260 and 285 Hz as 601, 689, 781 and
854 Hz, nine times in ten or more, and is right from 320 Hz up. On the real
Fish Crow calls it reads three times the spectrum's period in 79% of calls
spaced under 260 Hz, 58% of those at 260 to 300, 19% at 300 to 330, and none
above. One recording's calls read 283, 814, 824, 824 and 849 Hz while the
spectrum's period stays at 275 to 290 Hz. The same slip is rare on American Crows (2 of 928
calls). The meter's working floor is about 300 Hz, not the 260 its range says.

So: **the birds' harmonics are closer, by more than the README says. The
meter's "6.7 semitones lower" is an average of 11 below and 3 above. Whether a
misfiled Fish Crow pulls a place down or up depends on whether its spacing is
over or under about 300 Hz.**

**The one that slipped through reads high.** Recording 99375 is the only one
that passes the filter. In its American Crow windows the meter reads 890 Hz, 5
semitones above the American middle. A second one that BirdNET never calls a
Fish Crow (its best American Crow is 0.49, just under the bar) reads 866 Hz,
with calls at 330 to 354 Hz among calls at 854 to 917. The README never says
what the leaked recording measured.

**What does settle it.** Every recording of the patch and around it (5,884)
was read again call by call. A recording is flagged when most of its calls
either read under 450 Hz with the spectrum agreeing, or read three times the
spectrum's period. The flag fires on 72 of 94 recordings filed as Fish Crow,
on 15 of the 30 in the high lump, and on 0 of 90 American Crow recordings.

| | Recordings | Flagged |
|---|---:|---:|
| Patch | 1,592 | 13 (0.82%) |
| Around it | 4,292 | 42 (0.98%) |
| Patch, clear hexagons | 221 | 2 |
| Patch, Fish Crow country | 1,176 | 9 |
| Patch, a faint Fish Crow heard | 163 | 2 |

Patch minus around: −0.16 points (−0.80 to 0.44). Without the flagged
recordings the contrast is 0.64 (0.48 to 0.80); without any recording that has
even one flagged call, 0.63 (0.47 to 0.79). Of the patch's 253 recordings that
read 760 Hz or more, one is flagged. The patch sits 0.62 to 0.98 semitones
above its surroundings at the 1st, 5th, 10th, 25th, 50th, 75th, 90th, 95th and
99th percentile of recordings, which is a shift and not a second population.
And the contrast is not the meter's: on the spectrum's period it is 0.74 (0.47
to 1.01), on YIN 0.67 (0.45 to 0.87).

Limits of this part: for 139 of the 704 Fish Crow calls the spectrum estimate
found no ripple and cannot say what the spacing is (the meter reads most of
those high). The flag is tuned on calls BirdNET recognises as Fish Crow. A
Fish Crow that BirdNET hears as an American Crow may be one whose calls lack
the close spacing, and then neither this audit nor the experiment could see
it. YIN is the weakest of the three for these calls: when one partial near 1.5
kHz dominates it returns half that partial. Nobody listened here either.

## C. The checklists

[`audit_checklists.json`](audit/audit_checklists.json),
[`audit_witnesses.json`](audit/audit_witnesses.json)

**Other entries.** 316 codes on the lists are missing from `taxonomy.json`,
which holds species only. Named from the public list of species codes, two matter. The
American/Fish Crow slash (`y00414`) is on 6 lists, all of which also name a
Fish Crow. "crow sp." (`crow`) is on 59 lists (Rhode Island 26, Virginia 7,
Maryland 6, Pennsylvania 5, Florida 4, Louisiana 4), 38 of them without a Fish
Crow. Counting both moves exactly two hexagons from clear to Fish Crow
country, the two in Florida, and none in the patch.

**Two Florida hexagons count as clear, not one.** (12, −8) and (13, −8), the
Everglades and the south-west coast, 48 people. They read 1.61 semitones below
the other clear hexagons around the patch (−2.27 to −1.03). BirdNET refuses
7.4% of their recordings for a Fish Crow (9 of 122), the same as Fish Crow
country, against 0.25% in the other clear hexagons around (6 of 2,376).

| Clear hexagons kept | Both | A | B |
|---|---:|---:|---:|
| As planned | 0.69 (0.30 to 1.07) | 0.66 (0.20 to 1.07) | 0.78 (0.04 to 1.51) |
| Without the two in Florida | 0.50 (0.08 to 0.88) | 0.50 (0.02 to 0.93) | 0.51 (−0.24 to 1.20) |
| Also without the upper Texas coast | 0.45 (0.06 to 0.85) | 0.44 (−0.03 to 0.87) | 0.48 (−0.27 to 1.20) |
| Also without the Ozarks and Wichita hexagons | 0.45 (0.03 to 0.84) | 0.43 (−0.03 to 0.88) | 0.52 (−0.18 to 1.25) |
| Also without the Pittsburgh hexagon in the patch | 0.50 (0.07 to 0.93) | 0.42 (−0.10 to 0.90) | 0.78 (0.00 to 1.58) |
| Around: only clear hexagons north of 41° | 0.29 (−0.14 to 0.72) | 0.28 (−0.21 to 0.76) | 0.42 (−0.42 to 1.24) |
| The patch's clear hexagons against everything around | 0.54 (0.19 to 0.88) | 0.53 (0.09 to 0.91) | 0.59 (−0.06 to 1.24) |

Florida is certain. The Texas, Missouri, Kansas and Pittsburgh hexagons are at
the edge of the Fish Crow's range on general knowledge and I am less sure of
them. The plan's rule (pooled interval above zero, same sign in both archives)
still passes on every row but the north-only one, which was chosen after
looking and is not a planned test. The honest size of test 1 is about half a
semitone, with archive B unable to exclude zero.

**Clear is weak evidence.** Four of the patch's seven clear hexagons rest on 12
to 15 complete lists. Where one list in ten names a Fish Crow, a hexagon with
that many passes as clear 21% to 28% of the time, and in 5 of the patch's 15
Fish Crow country hexagons with ten lists fewer than one in ten does. One
clear hexagon rests on two observers. BirdNET refuses 4.5% of recordings in
the patch's clear hexagons against 0.25% in the clear hexagons around it
outside Florida.

**BirdNET is not a second witness to place.** All 9,635 recordings behind
"the two witnesses agree" were analysed with BirdNET's occurrence filter on,
so it can only name a Fish Crow where that filter expects one. Agreement
between it and the checklists is partly built in. (That the filter is itself
drawn from checklist data is my understanding of BirdNET, not something
checked here.)

**The hexagon of a list** is sensible: the mean position of its recordings,
and no list's recordings fall in two hexagons. 27 lists have no located
recording and are not on the map (one names a Fish Crow).

**Test 2 compares like with like, and holds.** Among outings with any complete
list the contrast is already 0.90, so the fair statement is that removing the
Fish Crow lists changes nothing (0.90 to 0.92), not that it rises from 0.73.
Inside Fish Crow country on both sides it is 0.97 (0.60 to 1.32). On outings
that *do* name a Fish Crow, both sides, it is 0.80 (0.04 to 1.57). One limit of
logic: the list is written by the person who filed the recording as an American
Crow, so it cannot catch their own misidentification, only Fish Crows they
knew were there.

## D. The verdict rule and the planted control

[`audit_planted.json`](audit/audit_planted.json), 100 maps a truth and 1,000
draws, fewer than the experiment's.

The rule in `checks.py` is PLAN.md's, sentence for sentence. Written again
from the plan it gives the same reading and the same five parts on the real
sample. Dealt again: whole patch high, "not Fish Crows" 95 of 100 (README 184
of 200); only Fish Crow country high, "Fish Crows" 86 and "not Fish Crows" 6
(185 and 8 of 200); no gap, never "not Fish Crows" (1 of 200).

Three things the control does not show:

- **Only test 1 is being tested.** With only Fish Crow country made high,
  tests 2 and 3 "keep the gap" in 99 and 100 maps of 100. The plant ignores
  lists and detections, so those two tests cannot see it. "Reads each truth
  right 92% of the time" is the power of the clear-hexagon test alone.
- **It assumes the lists are right about place.** Clear hexagons are clear by
  construction. Section C is about exactly the case it leaves out.
- **Dealt maps have no geography, and the real surroundings do.** Leaving the
  pieces around the patch as they are, dealing people inside the patch only
  and planting on Fish Crow country alone, the clear-hexagon contrast averages
  +0.20 where the truth is zero, and the backwards reading rises from 6 to 11
  in 100. That is mostly Florida again.

One small flaw of its own: dealing swaps each person's average but keeps their
own scatter, and for people who recorded on both sides that scatter is the
real gap. "No gap at all" maps still carry +0.10 in the clear-hexagon test and
+0.24 in the outing test on average, and test 2 "keeps the gap" in 10 of 100
of them. With the scatter taken out the two averages are +0.02 and 0.00 and
test 2 passes once. So the control's "no gap" world is not quite one: a
quarter of test 2's 0.92 is still in it. That makes the control a little
harder on "Fish Crows" and a little easier on "not Fish Crows". It touches
only the control, not the three tests on the real sample.

## E. README, sentence by sentence

Every figure in the tables matches `results.json` and `crosscheck.json`. Wrong
or overclaimed:

1. **"A fourth result makes the worry moot … would pull the patch down."**
   Overclaims, and promotes test 4 past the plan, which kept it out of the
   verdict. Replace with: "Known Fish Crow calls have harmonics about 330 Hz
   apart against about 660 Hz. The meter reads two-thirds of Fish Crow
   recordings there, 11 semitones below American Crows, and misreads the other
   third at three times the spacing, 3 semitones above. So a misfiled Fish
   Crow could move a place either way. Calls spaced that closely are 0.8% of
   the patch's recordings and 1.0% around it, and the contrast without them is
   0.64 (0.48 to 0.80)."
2. **"Five read above the American middle, at about 700 Hz, which is one
   semitone above … most of the patch would have to be Fish Crows."** Five is
   right. They read 685, 788, 790, 790 and 846 Hz, about 778 Hz, 2.9 semitones
   above. 700 Hz is the 90th percentile of all forty, not these five. At 2.9
   semitones a quarter of the patch would do, not most of it. And 29 of 94
   recordings read above the American middle.
3. **Table, "impossible: wrong direction" for pitch.** True of the average
   only. Say "−11 or +3 semitones depending on the recording".
4. **Table, "39%" for length.** A ratio of two differences whose intervals
   both include zero. Not a number.
5. **"Pitch does not rise with the share of lists naming a Fish Crow."** The
   interval is −1.5 to +1.4 per unit share, and the share runs 0 to 0.26, so
   the test cannot exclude a third of a semitone either way. "Cannot say."
6. **"Borrowed calls in clear hexagons … every interval including zero."**
   True of the three pooled intervals. Set 3 in archive A is +0.54 (0.03 to
   1.06), which is most of archive A's real 0.66. Say so.
7. **"One hexagon in Florida counts as clear."** Two, with 48 people, and they
   carry 0.20 of the 0.69.
8. **"The two witnesses agree."** 9 of the 15 refusals in clear hexagons
   around the patch are in those two Florida hexagons, and BirdNET's occurrence
   filter was on throughout. Give 6 of 2,376 and 9 of 122 separately and drop
   the word "agree".
9. **"But the patch's clear hexagons are not spotless … 4.5% against 9.7%."**
   The telling comparison is 4.5% against 0.25% in clear hexagons around it.
10. **"One would have passed"** should say what it read: 890 Hz. And of the 16
    older recordings BirdNET is unlikely to have learned from, 5 are not
    refused for a Fish Crow, against 1 of the 91 from Xeno-canto.
11. **"Field guides … can both be true."** A guess. The loudest partial is
    about a semitone higher in Fish Crow calls (1,490 against 1,405 Hz, −0.1
    to 1.9) and the centre of the spectrum is the same. Nothing measured shows
    what the ear hears as higher.
12. **"The open item in `FUTURE.txt` is closed."** It is still there in the
    working tree (line 37).
13. The Accents page (uncommitted) says "the gap is the same size where nobody
    listed one: 0.69" and "they would pull the average down, not up". Same two
    corrections: about half a semitone without Florida, and either way.

Nothing planned was dropped or changed in silence. The third planted truth and
the later checks are marked as added. The fetch of all 5,212 lists is called
"each the full count"; 395 are not complete lists.

## Could not check

- Whether the 555 recordings 0326 refused for a Fish Crow hold Fish Crows.
  They were never cut, so "the filter was removing them" rests on BirdNET.
- What BirdNET would say of the 107 with its occurrence filter on, as the
  sample had it. Where the filter leaves Fish Crow out, every Fish Crow would
  be named something else.
- Anything by ear.
- The Fish Crow range beyond general knowledge. The three edge-of-range
  exclusions in section C should be read as sensitivity, not correction.
- Why 0.8% to 1.0% of recordings on both sides have closely spaced calls.
  Some may be real Fish Crows, some rattles or young birds. The rate is the
  same in the clear hexagons around the patch (13 of 1,535), most of them far
  outside the Fish Crow's range, so most are not Fish Crows.
- Spectrograms were drawn and read during the audit and not kept in the tree.

## Running it again

From `audit/`, with the crowgpt venv. CPU only, each under about five minutes.

| Script | Part | Output |
|---|---|---|
| `audit_recompute.py` | A | `audit_recompute.json` |
| `audit_fishpitch.py` | B: the calls filed as Fish Crow by three other estimates | `audit_fishpitch.json` |
| `audit_synthetic.py` | B: the meter on made-up calls of known spacing | `audit_synthetic.json` |
| `audit_densecalls.py` | B: closely spaced calls in the patch and around it | `audit_densecalls.json` |
| `audit_checklists.py`, `audit_witnesses.py` | C | `audit_checklists.json`, `audit_witnesses.json` |
| `audit_planted.py` | D | `audit_planted.json` |
| `audit_laterchecks.py` | E | `audit_laterchecks.json` |

`audit_fishpitch.py` and `audit_densecalls.py` read every call from audio. Set
`AUDIT_CALLS` and `AUDIT_SIDES` to two file paths outside the tree to keep what
they read between runs. `audit_regions_without_stored_detections.json` holds
BirdNET's regions for the 16 recordings that had none stored, so BirdNET is
not run twice.
