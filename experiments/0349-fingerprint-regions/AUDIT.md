# Audit of 0349

**Verdict: stands. I could not break the headline, and one of the README's
checks shows less than it reads.** From BirdNET's fingerprint of a recording's
calls, West or East is guessed 84% of the time on recordists never seen. I got
84.2% (82.7 to 85.5) with my own model and scoring on the author's folds and
84.7% on twelve dealings of my own, and it survived every leak, every trivial
property of the cut-out and every slice I tried. The signal is in crow sounds:
other loud sounds from the same recordings, cut out and described the same
way, give 60% where the crow calls beside them give 82%.

What changed:

- **The background check could hardly have failed.** The quiet background
  mixed under a twin barely reaches its fingerprint. A model taught on purpose
  to find the host's side in a twin gets 52%. So "49%" is true and says little
  about the model. It says the quiet background is not in the fingerprint to be
  read.
- **"West" is two things.** California's recordists are called right 94% of
  the time and the interior West's 73%. A model taught only on California and
  the Northeast calls half the interior West western.
- **There is a line.** East of 100°W the guess is flat to the Atlantic. The
  README's "changes across the interior and not at a line" fits the western
  side only.

The code is in `audit/`. It loads the recordings through the experiment's
`Heard` and shares none of its folds, models or scoring, nor 0348's. It starts
from the same stored fingerprints, so I rebuilt 300 of them and 298 twins from
the audio with BirdNET on the CPU: every one matched the stored vector exactly.

Each script runs alone in under three minutes at eight threads and writes a
JSON beside it (`audit0349_leaks.py` writes `leaks.json`);
`audit0349_others.py` goes before `audit0349_othersread.py`. Caches go to a
temporary folder (`AUDIT0349_SCRATCH`) and are rebuilt when missing.

Every percentage below is balanced accuracy with each recordist weighing the
same, from models that never saw the recordist, unless it says "ranked".
Ranked is the chance that a western recordist scores more western than an
eastern one.

## 1. Order of events

`PLAN.md` was committed at 12:45 (279124e7), the five choices it left open at
12:50 (7f0e8029), the code and its self-test at 13:02 (2e90ea85, "nothing run
on real ones yet"), and the results at 13:08 (1249d763). `Verdict` in `run.py`
applies the bars as the plan states them. `doubts.py` first appears with the
results and the README says it was not planned. `twincheck.py` passes its
eight checks.

## 2. The headline again

| Figure | Author | Mine |
|---|---:|---:|
| West or East, one recording, the author's fold seed | 84.2% (82.7–85.5) | **84.2%** (82.7–85.5) |
| The same, ranked | 93.7% (92.6–94.7) | 93.7% (92.7–94.6) |
| Twelve other ways of dealing recordists into folds | | 84.7% (84.3 to 85.0 across them) |
| Everything one recordist uploaded | 87.4% | 87.4% |
| Three sides, six pieces | 76.2%, 51.3% | 76.2%, 51.3% |
| Seven measures | 69.2% | 68.9% |
| Quiet gaps alone | 61.8% | 61.8% |
| The call model shown only the gaps | 54.9% | 54.9% |
| Labels dealt among recordists | 49.0% | 50.4% (48.3–52.2) |
| Learned on archive A, scored on B; and back | 84.7%, 83.8% | 84.7%, 83.8% |
| Xeno-canto recordists in neither archive | 86.7% (73.8–96.9) | 86.7% (74.0–96.4) |
| Twins, the stranger's side, ranked | 91.8% | 91.7% |
| Twins, the background's side, ranked | 47.9%, 51.0% | 47.9%, 51.0% |
| Leftover after the seven measures | 80.7% | 80.3% |
| The 85 on both sides | 96.5% (91.8–100) | 96.5% (91.8–100) |

**Could not break it.** The scoring code does what it says.

The cut to 64 directions matters and was fixed in the plan: 8 directions give
75.6%, 16 give 81.9%, 64 give 84.4%, and all 1,024 with no cut give 80.9%. The
seven measures do no better with a boosted model (68.5%) or with every extra I
could give them (71.2% at best, section 9), so 69% is a fair figure for them.

## 3. Leaks a recordist-grouped fold would miss

| Check | West or East |
|---|---:|
| As the author grouped, six fold seeds (they differ by 0.2) | 84.6% |
| Copies and near pairs that might be copies dropped (171 recordings) | 84.7% |
| Stricter people: joined on a copy, one shared day within 1 km, or a spot within 200 m (2,621 from 3,061) | 84.8% |
| … and anyone recording within 10 km and a day of each other in one fold (largest group 567 recordings) | 84.7% |
| Map blocks of 2° by 2.5° held out whole, with everyone who recorded in them (214 blocks) | 83.7% |
| Blocks of 5° by 5° (66 blocks) | 83.2% |

**Could not break it.**

I compared loudness traces for 316,365 pairs of recordings by different
recordists: every pair BirdNET finds alike above 0.8, every pair within 50 km
and 30 days, and every pair of files of the same length. Three are the same
audio: one file in both archives under two recordists, 0, 12 and 48 km apart.
Two of them fell outside the author's search, which looks within 5 km, or
50 km and two days. All three are eastern on both copies. Another 81 pairs
match above 0.9 by chance, nearly all a file of a few seconds against a
stretch of a longer one, thousands of kilometres apart.

The nearest neighbours across recordists are not copies either. The closest
(likeness up to 0.99) are recordings whose one call is 80 ms long, the
shortest the finder accepts, over 1,000 km apart. A blip centred in three
seconds of silence looks like any other blip. About 7% of recordings on each
side have one, and the score does not depend on call length (section 4).

## 4. How the cut-out was made

What a boosted model guesses from properties of the cut-out and the file,
with no sound in them:

| Shown only | West or East |
|---|---:|
| Lengths of the calls BirdNET heard | 55.4% |
| How many calls were averaged (one, two or three) | 54.8% |
| Signal above noise | 49.9% |
| How much calling, file length, length of the gaps | 51.4% |
| File format and archive | 48.1% |
| Month, year and hour | 51.2% |
| Length of the fingerprint vector | 50.3% |
| All of those together | 56.7% |
| Spectrum and level of the quiet background | 57.8% |
| Everything above | 60.5% |

The fingerprint less what a forest predicts of its 64 directions from
everything above, fitted in the training folds: **82.9%**. With 32 directions
of the quiet-gap fingerprint added to what the forest knows: 83.0%. The forest
predicts a third of the fingerprint and takes a point and a half off the score.

Taught and scored inside one slice at a time:

| Slice | West or East | | Slice | West or East |
|---|---:|---|---|---:|
| One call averaged (959 recordings) | 79.2% | | mp3 | 84.0% |
| Two calls | 80.6% | | m4a | 81.3% |
| Three calls | 85.2% | | wav | 84.4% |
| Shortest third of calls | 82.8% | | Archive A alone | 83.7% |
| Middle third | 84.8% | | Archive B alone | 85.1% |
| Longest third | 84.7% | | 2019 and earlier | 82.4% |
| Faintest third of calls | 83.7% | | 2020 to 2022 | 84.2% |
| Middle third | 85.6% | | 2023 and later | 83.6% |
| Loudest third | 83.3% | | Winter, spring | 86.5%, 82.4% |
| Three calls, mp3, archive A, middle length (1,638) | 83.2% | | Summer, autumn | 79.6%, 86.8% |

**Could not break it.** West and East have the same mix of formats, archives,
years and months to within a few points. "Three clearest calls" is up to
three: 12% of recordings have one call and 12% have two.

Winter alone gives 86.5%, with no young birds calling. So a different mix of
ages, one of the README's candidates, is not what is read. Summer is the
weakest season.

## 5. The line between West and East

I wrote the six regions again from the description of their lines. All 8,759
labels agree. West is everything west of 102°W except the coast north of 42°N
and west of 121°W.

| Check | West or East |
|---|---:|
| Whole, my folds | 84.4% |
| Recordings within 4° of the line left out of training and scoring (262) | 87.0% |
| Within 6° left out (708) | 87.3% |
| Within 10° left out (1,732) | 88.3% |
| Only those within 6° of the line, scored by the whole model | 78.4% |
| California against the East | 91.8% |
| Interior West against the East | 80.6% |
| Interior West against the Midwest alone | 80.2% |
| Both sides between 36° and 44°N | 83.7% |
| Taught on California and the Northeast, scored on everyone between | 71.0% (ranked 83.6%) |

**Changed it.** The score does not lean on recordings near the line; it rises
without them. But the 84% is an average of two Wests. The ordinary model calls
94.5% of California's recordists right and 72.7% of the interior West's, and
half of the western recordings are Californian. The model taught on the two
coasts calls 50% of interior western recordists western and 92% of the Midwest
and South eastern: it ranks the interior correctly and puts it halfway.

Share of recordists the ordinary model calls western, by longitude:

| Longitude | Recordists | Called western | | Longitude | Recordists | Called western |
|---|---:|---:|---|---|---:|---:|
| 125–121°W | 183 | 95% | | 100–97°W | 121 | 12% |
| 121–118 | 122 | 92% | | 97–94 | 165 | 2% |
| 118–114 | 133 | 92% | | 94–90 | 167 | 9% |
| 114–110 | 97 | 73% | | 90–85 | 228 | 16% |
| 110–106 | 65 | 77% | | 85–80 | 612 | 13% |
| 106–104 | 98 | 71% | | 80–75 | 576 | 12% |
| 104–102 | 6 | 33% | | 75–70 | 460 | 13% |
| 102–100 | 7 | 57% | | 70–50 | 150 | 12% |

The model taught only on the coasts, which never saw the line, says the same.
It gives recordists between 114 and 102°W a chance of West of 0.40 to 0.46,
those between 102 and 97°W 0.12, and every band east of that 0.07 to 0.16.
So there is a step at the plains, where 13 recordists sit between 104 and
100°W, and a second step between the interior West and California. Nothing
drifts on the eastern side.

Is 102°W special? The same model asked to split the East in two at its middle
longitude gets 63.4%, and at its middle latitude 63.9%. The West split at its
middle longitude, which is nearly California against the interior, gets 73.3%.
The fingerprint places a recording somewhat everywhere and far best across
the plains.

What the same fingerprint says about the recording and not the crow: archive
A or B 58.9%, mp3 or not 59.5%, wav or m4a within archive B 55.7%, before 2021
or after 2022 59.3%, summer or winter 64.4%. It is a poor reader of the file
and a good reader of the side.

## 6. Is it another species?

BirdNET's species scores are one straight-line layer on the stored
fingerprint, so they can be read off it. On the 1,028 recordings with one
call, my reading of the American Crow score equals the stored one exactly.

- A species that is no crow scores above 0.1 in 1.3% of western and 2.4% of
  eastern recordings. When anything rivals American Crow it is another crow:
  Fish Crow first on both sides (17% West, 14% East above 0.1), then Rook,
  Carrion Crow, House Crow.
- American Crow's own score guesses the side 49.4% of the time.
- Scored by the ordinary model: recordings with crow at 0.9 or more 87.0%,
  with Fish Crow under 0.03 85.0%, with no other kind of bird above 0.01
  83.7%, with crow under 0.5 80.9%.
- Four scores alone (American Crow, Fish Crow, two ravens) guess 69.9%, as
  much as the seven measures.

**Could not break it.** It is not other birds in the cut-out and not misfiled
Fish Crows; the Midwest, with few Fish Crows, reads as eastern as the coast.
For what it is worth, to BirdNET a western American Crow leans towards Carrion
and Hooded Crow, by 0.9 and 0.8 of a spread.

## 7. The twin test

**The donor is the donor.** Drawing 0326's jobs again gives the same first
donor for all 8,585 twins. A twin's fingerprint is 0.94 alike to its donor's
own calls, 0.03 to its host's, and the donor is the single most alike of all
8,759 recordings for 86% of twins. 298 twins rebuilt from the named donor
match the stored ones exactly. Three twins have one recordist as host and
donor.

**The scoring is as described.** Voice by the model that never saw the donor's
recordist 91.7%, background by the one that never saw the host's 47.9% and
51.0%, the 1,443 seen by neither 92.3%. Four other fold seeds give 91.7 to
92.0 and 49.2 to 49.7. Scored 0348's way, by the host's model, the voice is
92.6%: the leak the author guarded against is worth one point.

**The background check has little power. Changed it.**

| Asked to find the host's side in a twin, stranger's side held fixed, ranked | |
|---|---:|
| The West or East model (the README's check) | 47.9%, 51.0% |
| A model taught on quiet gaps, shown the twins | 49.4% |
| A model taught on twins to name the host's side | 51.6% |
| The same, on the twin less its donor's own fingerprint | 55.5% |
| The same, shown the host's quiet gaps themselves | 69.9% |

Two twins of one donor in different hosts are 0.90 alike. A straight line
reads 33% of a recording's quiet-gap fingerprint from its own calls, 3% of
the host's from a twin, and 19% of the donor's from a twin, whose gaps are not
in the twin at all.

So the quiet background that is swapped is a small part of what a call's
fingerprint knows about its recording, and most of that knowledge travels
with the call. No model could have scored far from 50% on the README's check.
The conclusion survives for a plainer reason: something that is barely in the
fingerprint cannot be the source of 84%. But the check does not show that the
model ignores the recording. `twincheck.py` plants its hiss in the made-up
twin's fingerprint at full strength, which the real twins do not do.

Two more things narrow it. The quiet gaps are the quietest stretches, within
6 dB of the floor in the caw band, so anything loud in the recording is left
out of both the gaps and the twin's background. And the plan's own guess of a
52 to 55% leak is not ruled out by intervals of 42.5 to 53.2 and 48.2 to 53.6.

## 8. Other loud sounds in the same recordings

The control the twins cannot give. A crow's call and another loud sound in
the same twenty seconds share the recorder, the file, the place and its echo.
I cut up to three other sounds from each excerpt, with the same finder, the
same cut and the same centring in silence, and ran BirdNET on them (CPU,
16,367 sounds in 6,626 recordings, two and a half minutes).

| The West or East model, taught on crow calls, shown | Recordings | West or East | The same recordings' three calls |
|---|---:|---:|---:|
| Other sounds BirdNET calls a crow (0.5 or more) | 4,681 | 83.0% | 83.4% |
| Sounds with every crow species under 0.1 | 1,661 | 65.1% | |
| … under 0.02 | 1,255 | **60.0%** (56.1–63.8) | **82.2%** |
| … under 0.005 | 988 | 56.6% (52.6–60.4) | |
| No crow, and as long and loud as a typical call | 274 | 53.9% (46.2–63.6) | 83.0% |
| No crow, named as another species at 0.3 or more | 226 | 55.7% (46.2–64.4) | 83.5% |

The same 1,255 recordings' quiet gaps give 54.3%.

A model taught on crow calls might not know what to do with a jay. So two
models taught on those 1,255 recordings and nothing else: on their no-crow
sounds 58.2% (54.6–62.1), on their crow calls 80.2% (76.9–83.6). Same
recordists, same recorders, same places, same number of examples.

**Could not break it, and this is stronger evidence than the twins.** The
other crow calls in a recording carry the side as well as the three chosen
ones. Sounds that are no crow carry little, and less the surer BirdNET is that
they are no crow. Something of the recording does get through, 6 to 10 points
above chance, about what the quiet gaps show.

Limits: a sixth of recordings have a no-crow sound, a loud caw may carry an
echo that a nearer, fainter sound does not, and nobody listened to any of
them.

## 9. More than the seven measures

| The fingerprint less | West or East |
|---|---:|
| Nothing | 84.4% |
| A straight line from the seven medians (the author's) | 80.3% |
| A forest from the seven medians, out of fold | 82.0% |
| A forest given also the medians before conditions were removed, the spread of each measure across calls, and the count | 80.5% |
| … and the measures of the very calls BirdNET heard | 80.3% |

Twins less the forest from the seven medians: the stranger's side 89.3%
ranked, the background 49.2%.

**Could not break it.** Nothing stronger than a line takes more out. The
measures themselves, boosted and given the same extras, reach 71.2% at best.

On the author's own caveat, one look. If the leftover were what a noisy meter
loses, it should shrink where many calls were measured and the median is
steady:

| Calls measured | Measures, ranked | Leftover, ranked |
|---|---:|---:|
| One | 73.9% | 89.8% |
| 2 to 4 | 78.8% | 88.9% |
| 5 to 9 | 80.1% | 88.9% |
| 10 or more | 79.1% | 90.4% |

It does not shrink. Random error in the meter is not the explanation. A meter
that is wrong the same way every time still could be.

## 10. The 85 recordists on both sides

83 of the 85 have one account with recordings on both sides; the other two
were joined by name or by turning up together. 82 use the same file format on
both sides and 73 have a western and an eastern recording within two years.

| Western recordings score more western than the same person's eastern ones | |
|---|---:|
| All 85 | 96.5% (91.8–100) |
| The 83 with one account | 96.4% (91.6–100) |
| One account, same format, within two years (70) | 97.1% (92.9–100) |
| By account, no names joined (87 accounts) | 95.4% (90.8–98.9) |

Their western recordings are called western 84% of the time and their eastern
ones 14%. Everyone else's are 83% and 15%.

**Could not break it.** A recorder travels with its owner and the guess does
not.

## 11. `doubts.py` against its docstrings

Each of the four does what it says. `places_never_seen` drops every recordist
who recorded in the held-out state, as claimed. `LessTheRecording` takes out a
straight-line fit from the 50 conditions and 32 directions of the gaps; my
forest on more than that gives the same answer. `confident_crows` trains and
scores inside the surer half. `same_recordist` uses models that never saw the
person.

One small thing in `_by_state`: a state is filed on the side most of its
recordists are on, so the two western recordists in Texas are counted among
168 eastern ones, and likewise in Nebraska and the Dakotas. It moves no
figure in the README by a point.

## What I could not check

- What the fingerprint hears. Pitch and roughness heard better, or something
  else, is as open as the author left it.
- Echo on the crow's own call. Sections 8 and 10 rule out the recorder and
  most of the place. A caw carries further than most sounds near it, and a
  filtered or shortened call described again would settle it.
- Whether the three clearest calls are caws. I used BirdNET's own scores and
  looked at no pictures; nobody listened.
- Whether BirdNET was trained on some of these recordings. It learned species
  and not places, so I do not see how that would help it, and did not test it.
- Body size, subspecies and learning cannot be told apart here.
- The Northwest coast and the six pieces beyond getting the same figures.
- I did not run `run.py` or `doubts.py`; they write into the folder. Every
  figure I quote from them I got with my own code.

## README sentences to change

1. "…and say nothing about the recording they were put in (49%)." Add: the
   quiet background that is swapped hardly reaches the fingerprint (a model
   taught to find it gets 52%), so this could not have come out far from 50%.
2. "…that the recording's own background is not what is being read." Say
   "quiet background", and cite section 8 for the rest of the recording: other
   loud sounds from the same recordings give 60% where the crow calls give
   82%.
3. "…and a small leak from the background (52 to 55%), which is not there."
   The intervals reach 53.2% and 53.6%. Say it was not seen and that a leak of
   two or three points is not ruled out.
4. "That reads like a voice that changes across the interior and not at a
   line, and nothing here tests it." The eastern side is flat from 100°W to
   the Atlantic and the step falls across the plains. The interior West sits
   between California and the East. Section 5 tests it.
5. The headline. Add that California is 94% and the interior West 73%, or
   92% and 81% each against the East.
6. "Same person, and presumably the same recorder." 83 of 85 are one account
   and 70 use one format within two years; say so.
7. "…a recording's three clearest calls". Up to three: a quarter of
   recordings have one or two, and score 79% and 81%.
8. The candidates in "What this does and does not show". A different mix of
   ages is unlikely (winter alone 86.5%). So is a different mix of call types
   as far as the shipped call-type model can tell: recordings it types mostly
   as plain calls give 80.9%, the rest 85.5%, and the share typed plain is 30%
   West and 27% East. How sound carries is narrowed by section 8.
