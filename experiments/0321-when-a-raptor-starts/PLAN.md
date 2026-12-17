# 0321 · Does crow calling change when a raptor is first heard?

Written 2026-12-16 before any crow measurement around a raptor onset. Known
at the time of writing: 0119's cached windows hold 69 recordings from 66
observers with crows calling before a first raptor detection at 0.5 or more
and at least 9 s of raptor-free lead, 42 recordings at 0.7. No calling rate
has been looked at around any of them.

## Question

Within one recording, do crows call more or less, or differently, once a
hawk, eagle, falcon or large owl is first heard, beyond what happens when
any other bird is first heard?

## Data

Part 1 scans every recording with BirdNET (3 s windows every 1.5 s, all
species at 0.1, faint ones to 0.03): the 5,161 recordings of 0119, American
Crow files over 300 s, and other Corvus files of 24 s or more. Part 2 uses
every file scanned from those three parts. Jackdaws are scanned for others
and left out here.

## Events

The same code makes both kinds, and only the species list differs.

* **Raptor**: Accipiter, Astur, Buteo, Parabuteo, Falco, Haliaeetus,
  Aquila, Clanga, Nisaetus, Circus, Milvus, Haliastur, Pandion, Bubo,
  Strix, Asio, Tyto. No vultures, small owls, nighthawks or shrikes.
* **Ordinary bird (placebo)**: passerines other than corvids, shrikes and
  starlings, and no mimids, in files with no raptor of any kind at 0.1.
* The onset window is the first at confidence 0.5 or more. No species of
  the event's kind may reach 0.1 in an earlier window, except the window
  just before, which then becomes the onset window. For the placebo the
  rule applies to the species itself, since other songbirds are everywhere.
* The species must be expected at the place by BirdNET's own range model
  (0.03 in any week). Events without coordinates are dropped.
* Before = the L seconds ending at the onset window's start. After = the L
  seconds starting 1.5 s later. L is the largest value up to 15 s that fits
  both sides, and at least 9 s.
* At least two caws before, and a Corvus detection of 0.5 or more before.
* Drop files where more than 5% of samples are digital silence in either
  side, or the background (10th percentile of 50 ms frames) moves more than
  6 dB between sides: these are cuts, fades or a turned microphone.
* Identical decoded audio is used once. First event per recording. Kinds
  are never mixed within a recording.

**Looking at the raptors.** Every raptor candidate and an equal number of
placebo candidates go on shuffled spectrogram panels. The question is only
whether the named species' sound is there and is not a crow, a jay or noise.
Answers are yes, no or unsure, and are frozen in a committed file before any
raptor event is measured. The primary uses yes only. The panels show crow
calls too, so the review is not blind to them. Hawk events with a jay at 0.1
or more within 30 s of the onset are dropped from the primary as possible
imitations.

## Counting caws without being fooled by the new sound

Find energy events, cut each out alone, centre it in three seconds of
silence, and let BirdNET say whether it is a Corvus. The count is events
that pass. The gate is set from the before side only and used on both.

The settings (band, gate, pass score) are chosen on two things that contain
no raptor event: the placebo events of the development half of people
(hash of the name), and overlays with a known answer. They are then frozen
in settings.json and committed.

**Overlays.** Take crow recordings with no raptor, add real raptor sounds
from other recordings (crow-free windows) starting at a random moment and
repeating at natural gaps, at levels spanning those seen in real events.
Run everything, including finding the onset with BirdNET. The crows cannot
have heard it, so any change is an artefact of masking or of the onset being
found in a lull. Do the same with songbird sounds.

## Primary test

For each event, D = ln((caws after + 0.5) / (caws before + 0.5)). Match each
raptor event to five placebo events from different people, the same species
group (American Crow, or other Corvus), nearest on log caws before, seconds
before the onset, onset confidence, caw level over background, and 0109's
crowd score before. The estimate is raptor D minus the mean D of its matches,
averaged within person and then over people. The p value comes from 10,000
random reassignments of which member of each matched set is the raptor. The
interval is a bootstrap over people on both sides. All raptor events are
scored once. They are not split, because the sample is too small, and no
setting is chosen on them.

**Pass bar.** p < 0.05, the 95% interval excludes zero, and it still does
after subtracting the overlay artefact (raptor overlay D minus songbird
overlay D). At least 30 people.

* Passes: crows change their calling rate when a raptor is heard. State the
  direction and size. Next step is single onsets with video.
* Does not pass and the interval lies inside ±0.22 (a quarter more or a
  fifth less): a null worth acting on. Stop looking for raptor responses
  in this archive.
* Does not pass and the interval is wider: underpowered. Say how many
  events are needed, from the spread of the placebo events.

## Secondary, Holm over six

Same matching and same test, at least three caws on each side, caws whose
cut-out also scores the new species at 0.1 or more left out: median caw
duration, median interval between caw starts (gaps under 2 s), peak
frequency, harshness (spectral flatness 500-4500 Hz), caw level, and the
crowd score on windows free of the new species.

## Controls reported with the primary

1. The two overlay artefacts.
2. Background level, after minus before, in 50 ms frames without a caw. A
   change would mean the recordist or the place changed.
3. Crow share of BirdNET windows instead of caw counts.
4. American Crow alone, other Corvus alone, onset confidence 0.7 or more,
   yes plus unsure, jays kept.
5. Placebo against placebo: the same test with random placebo events in the
   raptor role, to check the p value is honest.

## Known limits, accepted beforehand

The crows may have seen the bird long before it called. A raptor often calls
because crows are mobbing it, so the crows may have caused the onset. Both
pull the effect towards zero or reverse the order of cause. A pass would be
a change in time, and no more than that.

## Changes made before any raptor onset was measured

Added 2026-12-16, after about 600 files were scanned and after a trial on
seven development recordings with one hawk added by hand. No crow count
around a real raptor onset has been seen.

* **Scan.** The other Corvus files are read for their first 300 s and
  jackdaws are not scanned, to save four hours. American Crow files keep
  the full 1,800 s.
* **Counting.** The trial showed the plain count is badly masked: a hawk as
  loud as the caws cut the caws found from 19 to 8 in one file and from 16
  to 3 in another, with the crows unchanged. So twelve estimators compete:
  events from the 600-4500 or 600-2000 Hz band (the second judged on sound
  low-passed at 2000 Hz), a plain count or a rate over the time not covered
  by the newcomer, and pass scores of 0.2, 0.35 and 0.5. D is the log ratio
  of the two rates with 0.5 added to each count. A side with less than a
  third of its time uncovered is dropped.
* **Choosing.** Take the estimator with the smallest expected squared error
  for 40 people: (masking shift of raptor overlays)² + (the same for
  songbird overlays)² + (variance of D between people in the development
  placebo events) / 40. Masking shift is D on the mixture minus D on the
  same recording without the added sound.
* **Overlays.** 240 mixtures per half of people, half raptors and half
  songbirds, with the newcomer's peaks 15 and 7.5 dB below, equal to, and
  7.5 dB above the caws' peaks. Development half chooses, the other half
  gives the artefact that is subtracted from the primary.
* **Matches.** Three placebo events per raptor event, not five. Counting
  candidates after 1,339 files gave 16 raptor and 78 placebo events, so five
  would use nearly every placebo event and match badly.

The counter was also checked against 64 recordings of Carrion Crows from 41
people with hand-marked calls (check.py). The wide band finds 96% of marked
calls at a pass score of 0.2 and 94% at 0.35.

More changes, 2026-12-16 evening, after looking at the first 114 panels and
still before any crow count:

* **Joined recordings.** Some files are cuts joined with a second of digital
  silence. Drop any event, of either kind, with 0.2 s or more below -100 dBFS
  between the start of before and the end of after.
* **Reposts.** Two panels showed one recording in two encodings. Events whose
  crow-band envelope matches an earlier event at r > 0.95 are dropped.
* **Absence.** Earlier windows must stay below 0.2, not 0.1, for both kinds.
  The 0.1 rule dropped 91 recordings with a raptor at 0.5. For raptors every
  earlier window at 0.1 to 0.2 is looked at, and the event is dropped if the
  raptor is already there.
* Review is done in batches as scans finish. The first batch (57 raptor
  candidates) gave 36 yes, 8 no, 13 unsure.

Final counts, 2026-12-16 23:55, still before any crow count at a raptor
onset: 9,673 recordings scanned, 115 raptor candidates less one repost, 7 of
them dropped because the raptor is visible in an earlier window. The chosen
counter is the 600-4500 Hz band, calls per uncovered second, pass score 0.2
(settings.json). With 40 people and three matches each, an effect has to be
about 0.46 log units, 58% more or 37% fewer calls, to be found four times in
five. The plan's null band of 0.22 cannot be reached with this sample, so a
result that does not pass will be reported as underpowered for small effects.
