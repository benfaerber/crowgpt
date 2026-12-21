# What CrowGPT can hear

**Evidence through experiment 0195 · 16 December 2026**

A crow starts a run of calls, slows down and pauses. Another sound arrives.
We can estimate when the next call was due, how much the sound changed, and
sometimes which of two familiar birds called first. Those measurements
let us ask whether the next bird responded to something specific.

[Hear the rhythms](http://127.0.0.1:8172/) · [Compare all 28 exchanges](http://127.0.0.1:8180/) · [Earlier field examples](http://127.0.0.1:8146/)

These players run on the project computer. This guide groups positive
findings by question and includes later tests that changed the interpretation.
Experiment numbers link to the underlying reports. Many studies reuse the
same recordings. AUC measures how often a positive example ranks above a
negative one, counting ties as half. AUC of 0.5 is chance. Balanced accuracy
gives each class equal weight.

## 1. The rhythm has a direction

| Observation | Evidence | Why it matters |
|---|---|---|
| Calls gradually spread out | Across 2,773 American Crow sequences from 519 held-out recordists, the last interval exceeded the previous one 68% of the time. In six-call sequences the average intervals were 469, 494, 523, 544 and 560 ms. [0141](0141-caw-timing/README.md) · [0145](0145-where-do-calls-slow/README.md) | The change develops over several calls. There is little evidence of a special extra delay at the end. |
| Quiet gaps explain most of the change | Each step added about 23 ms between onsets. The measured caw shortened by 6 ms while the following gap grew by 29 ms. [0148](0148-why-do-caws-slow/README.md) | Duration and silence need separate measurements. |
| The rhythm often restarts | Across 931 pairs of runs, average spacing went from 468 ms at the opening to 539 ms at the end and back to 470 ms after a break. The next run opened faster than the previous ending 74.8% of the time. Common Ravens showed a similar pattern. [0160](0160-rhythm-across-pauses/README.md) · [0162](0162-tempo-reset/README.md) | A previous opening is a better starting estimate than a previous ending. The caller could change across the break. |
| The middle carries timing information | After discarding both end calls, timing alone distinguished forward from backward order in 69.9% of 1,055 American Crow test sequences, and 63.1% across 11 species. [0172](0172-rhythm-direction/README.md) | The finding survives removal of the most obvious boundary cues. |
| The pattern extends across species | In additional recordings, 11 of 12 species with enough contributors leaned toward slowing. The equal-species average was 67.0% across 464 sequences. [0171](0171-slowing-across-species/README.md) | Direction generalizes better than a single speed-adjusted curve. Individual species have different uncertainty. [0173](0173-shared-tempo/README.md) · [0174](0174-how-slowing-scales/README.md) · [0176](0176-phase-stability/README.md) |

The first three observations fit together. A longer pause after each caw
can spread out the beats even when each caw becomes slightly shorter.
The data leave breathing, attention, coordination and recording selection
open as possible explanations.

## 2. A rhythm gives us a forecast

**When will the next call arrive, if there is one?** The answer is
more predictable than the exact number remaining.

- **Before a second call.** A wider loud portion of the first caw was
  associated with a longer opening interval. Combining first-call durations
  with the previous opening reduced average timing error to 59 ms on selected
  American Crow transitions, versus 90 ms copying the previous opening.
  This used offline measurements. A stricter test at 302 ms improved AUC
  from 0.657 to 0.698 for an onset 100–350 ms later. The fade result did
  not transfer reliably to ravens. [0163](0163-pace-in-one-caw/README.md) · [0164](0164-which-side-of-the-call/README.md) · [0165](0165-rhythm-forecast/README.md) · [0166](0166-forecast-at-the-fade/README.md) · [0167](0167-the-next-quarter-second/README.md)
- **During a run.** A timing model learned on American Crows reduced mean
  absolute error from 105 to 90 ms on 7,009 forecasts. Across 6,358 forecasts
  from 17 other species it reduced error from 164 to 143 ms. A simple trend
  already reached 146 ms there. The largest benefit was avoiding big errors.
  [0175](0175-where-the-next-beat-falls/README.md)
- **For two familiar Hooded Crows.** Among 194 recordings with a third call,
  repeating the first interval put that call within 100 ms in 189 cases,
  versus 151 using the bird's typical interval. These were selected short,
  regular solo sequences. [0152](0152-listeners-clock/README.md)
- **Whether the run continues.** Among runs reaching three calls, 82% of
  those opening under 400 ms reached four, versus 48% with openings of
  700 ms or more. A model using the first two calls scored 67.5% against
  a 64.3% baseline. A simple chance of stopping per second reproduced much
  of the effect. Evidence that a bird chose its count up front is weak.
  [0147](0147-how-early-is-count-predictable/README.md) · [0149](0149-stop-by-time-or-count/README.md) · [0177](0177-count-from-drift/README.md)
- **When a break is likely.** Recent spacing helped forecast a fixed pause,
  and loudness over time added a small clue. The benefit depended on the
  definition of a pause. A prior count helped estimate the mix of counts
  within a file, yet adjacent runs rarely repeated counts more than
  expected. A rule for finding hidden breaks reached 70.8% in the original
  comparison and was inconclusive on fresh material. [0138](0138-caw-endings/README.md) · [0143](0143-predict-the-pause/README.md) · [0153](0153-sound-before-silence/README.md) ·
  [0154](0154-hearing-a-pause/README.md) · [0161](0161-repeating-counts/README.md) · [0168](0168-hidden-boundaries/README.md) · [0169](0169-boundaries-without-edges/README.md) · [0170](0170-fresh-recordings/README.md)

## 3. Count, caller and response are different questions

A single Xeno-canto observer supplied a useful series of **362 recordings of
14 named Hooded Crows on 175 dates**. Later screening found 194 additional
usable solos. That series makes it possible to compare the same bird across
dates and different birds recorded under similar conditions. [0139](0139-named-crows/README.md) · [0180](0180-unseen-named-calls/README.md)

| Question | Result | Limitation |
|---|---|---|
| Can we reproduce the observer's labels? | Count alone recovered 90/96 labels on other birds and dates. Two, three, four and five calls closely tracked “attention”, “contact”, “appropriation” and “reporting”. [0139](0139-named-crows/README.md) | The observer may use count to assign the label. No independent behavioral test establishes those meanings. |
| Can we distinguish two known partners? | The voice model got 95/116 additional solo recordings right after excluding all 77 test dates. Balanced accuracy was 81.9%, versus 51.5% for quiet audio and 73.2% for a sex model trained on other birds. [0179](0179-voice-across-dates/README.md) · [0180](0180-unseen-named-calls/README.md) · [0181](0181-sex-or-voice/README.md) · [0184](0184-pair-specific-signal/README.md) | Necklace and Half Dome differ in sex. A pair-specific advantage can include call habits and surroundings. |
| Can we recognize individuals of the same sex? | Across 12 binary comparisons, spectrum scored 73.5% against 66.9% from quiet audio. With stricter three-date and count matching, voice retrieval fell to 57.7% with a wide interval. Tempo alone fell to chance. [0178](0178-tempo-and-identity/README.md) · [0185](0185-same-sex-identification/README.md) · [0186](0186-same-day-lineup/README.md) | Recording conditions reveal information. Identification of arbitrary field birds remains open. |
| Can we tell who went first? | On the same 25 exchanges, the previous method got 16 orders right and the new one 23. Seven corrections, no losses. Across all 28 files the new method got 24 orders right, reversed three and missed one. [0140](0140-who-answered/README.md) · [0182](0182-shared-microphone/README.md) · [0183](0183-hard-exchanges/README.md) · [0187](0187-quiet-partner/README.md) · [0195](0195-same-exchanges/README.md) | Ranking assumes both partners are present. Independently assigning each name got both right in 16/27. Models trained entirely on other birds got 21/27 orders right. The detector was refined on these exchanges. |

**The practical improvement came from hearing the quieter partner.**
Replacing the voice model while keeping the old loud-event selection
left the score at 16/25. Searching for local peaks recovered faint events.
In exchange for higher coverage, predicted switches in solo controls
rose from 3/36 to 6/35 scorable files. Try clips 08, 12 and 19 in the
[comparison player](http://127.0.0.1:8180/) to hear a clear exchange,
a reversed overlap and a correct ranking with two identical name guesses.

## 4. When did another voice enter?

The sound changed more across the marked handoff than between the preceding
two calls in **50/50 eligible exchanges**. In 49/50 it also changed more
than when a preceding call was replayed at the reply's level with local
background noise. Loudness itself changed more in 49/50. The analyst used
spectrograms to mark turns, which favors visible changes. These comparisons
tell us what already marked replies look like. [0191](0191-changing-voices/README.md) · [0192](0192-fake-replies/README.md)

Finding them unaided is harder. Searching for the largest jump in spectrum
located 29/56 marked replies within 150 ms. Loudness found 30. A comparison
of average spectra on either side of a proposed split found 33. A separate
automatic threshold falsely flagged 39/116 solos. [0190](0190-finding-the-reply/README.md) · [0193](0193-first-change/README.md)

Across four additional pairs, spectrum variation ranked a duet above
a solo 87.6% of the time when matching location, device and event count.
In the five-pair test that held out each pair and its dates, simple cues
such as duration, gaps and level variation already achieved mean AUC 0.874.
Adding spectrum changes yielded 0.859. A microphone can pick up a different
dominant source even if the first bird never changes how it calls.
[0151](0151-stereo-entries/README.md) · [0156](0156-solo-and-exchange/README.md) · [0157](0157-visible-company/README.md) · [0158](0158-two-sources/README.md) · [0188](0188-solo-or-duet/README.md) · [0189](0189-other-duets/README.md) · [0194](0194-unfamiliar-pairs/README.md)

**A useful counterexample is clip 12.** One bird began about 240 ms
before the other's fifth call. Its entry is compatible with joining an
ongoing run. The automatic model reversed their order. Across exchanges,
the partners' first intervals were no closer than mismatched replies
from other dates, 140 versus 139 ms apart. There is currently little
evidence of deliberate tempo matching or reliably anticipating the end.
[0150](0150-when-does-the-partner-enter/README.md) · [0152](0152-listeners-clock/README.md) · [0155](0155-familiar-voices/README.md) · [0159](0159-matching-the-partner/README.md)

## 5. What can we learn about the scene?

| Finding | How to use it |
|---|---|
| **One crow versus several.** Within a call type, CrowGPT features achieved AUC 0.845, versus 0.806 for BirdNET. [0109](0109-can-the-number-of-crows-be-heard/README.md) · [0112](0112-does-crowgpt-hear-what-birdnet-misses/README.md) | Control for crowd size before interpreting alarm intensity or roost sounds. This is a binary comparison, not an exact head count. |
| **Juvenile begging.** An American Crow model ranked begging above foraging on 9/10 shared Hooded Crow dates, 7/8 after matching equipment and site. Both marked phone captures were in the top four of 29. [0110](0110-which-contexts-are-readable-outside-the-archives/README.md) · [0111](0111-how-often-does-the-begging-head-cry-wolf/README.md) · [0142](0142-begging-or-foraging/README.md) · [0144](0144-young-corvids/README.md) · [0146](0146-field-check/README.md) | Search for episodes of solicitation. The broader four-species average AUC of 0.598 was uncertain. False alarms reached 21% on one archive test. Hunger and whether a request succeeds remain unknown. |
| **Threat movement.** Recordings of perched versus flying hawks could be distinguished across collections, including AUC 0.854 transferring from Eurasian corvids to American Crow videos. [0104](0104-does-owl-vs-hawk-survive-perched/README.md) · [0116](0116-sibling-checklist-posture-recovery/README.md) · [0117](0117-cross-corvus-predator-and-posture/README.md) · [0118](0118-demixing-overlapping-mobs/README.md) · [0122](0122-confirmatory-posture-and-transitions/README.md) | Background alone scored 0.762 in a video audit. The recording contains scene information, but the caw's contribution is uncertain. Controlling posture weakened evidence for owl versus hawk. [0103](0103-caw-level-and-posture-controls/README.md) · [0106](0106-does-owl-vs-hawk-replicate-outside-the-archives/README.md) · [0125](0125-perched-flying-nonpredator/README.md) |
| **The caller's own flight.** Isolated caws and vocal features showed modest transfer to verified flight versus perch videos, AUC 0.696 and 0.685. Lower harmonic structure in flight was a consistent lead. [0113](0113-does-one-crow-call-differently-by-context/README.md) · [0128](0128-flying-vs-perched-caller/README.md) | Check signal quality and distance. Simpler claims about shorter flight calls did not survive those controls. |
| **Recognizable sounds.** A Hooded Crow contact-call search reached AUC 0.97 in a selected set. The rattle classifier reached 0.967 in grouped evaluation. [0060](0060-can-birdnet-hear-a-contact-call/README.md) · [0061](0061-is-a-contact-call-lemon-shaped/README.md) · [0062](0062-do-embeddings-rank-contact-calls/README.md) · [0121](0121-validating-the-next-analyzer-head/README.md) | Find comparable examples for review. Recognizing a sound category does not establish its function. |

The behavior tests explain why the distinctions matter. A model can hear
the size of a mob, a feeder's surroundings or the distance to the bird.
Those cues helped predict scene labels. Tests of an adult “food here”
call, a summons that brings another crow, and a specific predator name
did not withstand the stronger controls. [0102](0102-archive-remarks-semantics/README.md) · [0107](0107-is-urgency-the-axis/README.md) · [0114](0114-how-much-do-the-calls-say-about-the-scene/README.md) · [0115](0115-does-bout-syntax-carry-context-or-predator/README.md) ·
[0119](0119-do-calls-predict-what-happens-next/README.md) · [0126](0126-video-summon-call/README.md) · [0127](0127-food-here-call/README.md)

## 6. What the engineering successes make possible

- **Collect and retrieve.** Lossless storage, field microphone tests and
  pocket listening made longer observation practical. The local scouting
  studies narrowed where to look for larger groups. [0007](0007-wav-vs-flac/README.md) · [0009](0009-is-the-new-mic-worth-it/README.md) · [0010](0010-does-the-windshield-help/README.md) ·
  [0011](0011-an-hour-of-pocket-listening/README.md) · [0083](0083-where-are-the-tall-trees/README.md) · [0084](0084-where-should-i-scout/README.md) · [0124](0124-where-is-the-salt-lake-roost/README.md)
- **Check the scene visually.** Combining whole photos with bird crops
  improved balanced crow-versus-raven classification from 90.9% to 93.2%.
  Location helped with look-alikes. Six video screening measures passed
  their targets, including visible bird count, distance and food in view.
  Both bill tips were localized within ten pixels in 78/90 stills.
  These tools help select clips. The supervised visible-caller test was
  36/70, so motion alone cannot reliably assign a caw to a bird.
  [0090](0090-can-bioclip-name-the-crow-in-a-photo/README.md) · [0091](0091-does-location-settle-the-lookalike-corvids/README.md) · [0092](0092-does-cropping-to-the-bird-help-photo-id/README.md) · [0093](0093-can-a-cheaper-detector-find-the-bird/README.md) · [0129](0129-dense-video-index/README.md) · [0131](0131-takeoff-finder/README.md) · [0132](0132-audiovisual-caller/README.md) · [0133](0133-bill-and-throat/README.md) · [0134](0134-supervised-caller/README.md) ·
  [0135](0135-silent-bill/README.md) · [0136](0136-open-bill/README.md) · [0137](0137-bill-landmarks/README.md)
- **Separate and generate audio.** Controlled two-crow mixtures showed
  that audio separation can help recover overlapping sources. Early
  conditioning changed the distribution of generated calls. Improved
  decoding, longer training and the Dual-AR architecture improved audio
  measurements or efficiency. Quality conditioning raised median generated
  signal-to-noise ratio from 16.9 to 24.3 dB. These are useful controls for
  varying one sound property at a time. No result here establishes what
  a crow understands from synthetic audio.
  [0021](0021-does-the-call-type-token-do-anything/README.md) · [0041](0041-a-forced-choice-instrument/README.md) · [0063](0063-did-the-decoder-finetune-clear-its-gate/README.md) · [0074](0074-can-the-long-window-take-orders/README.md) · [0087](0087-can-crow-chat-generate-on-cpu/README.md) · [0097](0097-is-it-the-size-or-the-steps/README.md) · [0098](0098-how-much-faster-is-the-trimmed-trainer/README.md) · [0099](0099-architecture-and-objective-shootout/README.md) · [0100](0100-scaling-dualar/README.md) · [0101](0101-quality-conditioned-dualar/README.md) · [0118](0118-demixing-overlapping-mobs/README.md)

## The combined experiment worth doing

**Does the timing of one bird's entry predict how the first bird changes
its next call?** This would connect the rhythm and identity work to a
measurable social outcome.

1. Use clear exchanges with independently checked caller roles and times.
   Estimate the next beat from the opening bird's history alone.
2. Measure whether a partner enters early, near the expected beat or later.
   Compare against solo runs matched on bird, call position, pace,
   recording conditions and time already elapsed without another call.
3. Score whether the original caller continues, delays or stops.
   Treat masked calls as uncertain. Test against artificial mixtures
   and time-shifted replies to quantify missed detections.
4. Hold out complete dates and, where possible, entire pairs. Compare
   against a model using only timing, loudness and crowd information.

A reproducible effect would show that partner timing predicts a change
in the first bird's behavior. A shared disturbance could still affect both
birds. These experiments have measured the ingredients separately. The
combined prediction has yet to be demonstrated.
