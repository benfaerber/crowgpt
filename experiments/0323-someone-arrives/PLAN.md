# 0323 · What changes in the calling when another crow lands nearby?

**Written 2026-12-16, before any strip of frames was looked at and before
calls were compared before and after any arrival.** What had been done by
then: candidate moments were counted, the call counter was tried on mixtures
with a known answer, and the spread of the main measure was taken from
moments with no arrival.

## Question

Inside one clip, with one microphone and one background, do crows call more,
less or differently in the nine seconds after another crow comes to rest
beside one already in view, compared with the nine seconds before? And the
same for a raptor coming into view.

## Finding the moments

`moments.py` reads 0129's boxes again instead of its arrival list, which
counted every track that broke and restarted. A candidate arrival is a new
track that comes to rest while another bird stays in view, where the number
of birds in view goes up and stays up, the place was empty before, the
picture at that place changed, and the camera held still for three seconds
either side. One to four birds in view beforehand. All clips count, not only
those steady throughout.

A quiet moment is one with a bird in view and the number in view unchanged
for six seconds either side, at least 12 s from any candidate arrival.

Clips with more than a tenth music are left out. Recordings posted twice are
found by their sound (`duplicates.py`); one copy is kept and their uploaders
count as one person.

## Choosing strips without seeing the answer

`listen.py gate` hears the sound around each candidate. A moment goes on when
there are at least two crow calls in all, both sides together. For candidate
arrivals only that total is written to disk, never how it splits, so neither
the selection nor the coder can favour a direction.

Strips: up to two candidates a person (crow-like newcomers first, then those
seen moving, then the largest), and 36 quiet moments as decoys, one a person,
shuffled together under numbers.

## Reading the strips

Twelve stamped frames 0.4 s apart, cropped to the birds, no sound, no box, no
hint of what the index thought. One coder (this agent) reads each strip once
and writes: whether a bird arrives and stays beside one already there, the
stamp of the first frame in which it is down, whether it flew or walked, how
many were in view before, whether a person, a hand or put-out food is in
view, and whether the newcomer is a crow. Moving the camera onto a bird is
not an arrival. All 58 raptor entries in the index are read the same way from
frames 1 s apart. Thirty strips are read a second time, in a new order, after
the rest, to measure how repeatable the reading is.

The marks are frozen and committed, with their SHA-256, before
`listen.py events` hears anything at the marked times.

An arrival is **verified** when the mark says a bird arrived and stayed, at
least one bird was in view before, and the newcomer is not some other
species. A decoy on which something arrived is taken out of the controls.

## Measurement (`calls.py`)

The excerpt runs the same whole number of 1.5 s steps each side of the marked
time, nine seconds at most and six at least. BirdNET reads 3 s windows laid
from the moment outwards, so no window holds sound from both sides. Calls are
humps in the 700-4500 Hz loudness that stand 8 dB clear of one floor taken
over the whole excerpt, 80-700 ms long, inside windows BirdNET gives a
*Corvus* at 0.25 or more. Calls within 0.5 s of the moment are dropped.

### What the counter does to a known answer

`mixtures.py`, 100 excerpts with no arrival, something added to the second
half only (`mixtures-summary.json`):

| Added after the moment | Level | Original calls still found | Shift, true | Shift, measured |
|---|---:|---:|---:|---:|
| nothing | | | | -0.01 |
| another recordist's calls | -6 dB | 83% | +0.30 | +0.18 |
| | 0 dB | 71% | +0.30 | +0.20 |
| | +6 dB | 59% | +0.30 | +0.19 |
| another recordist's crow-free background | -18 dB | 70% | -0.01 | -0.13 |
| | -12 dB | 59% | -0.01 | -0.19 |
| | -6 dB | 33% | -0.01 | -0.43 |

So a second caller is under-counted by about a third but does not turn into a
fall; **a louder background does turn into a false fall**. 0103's counter,
which resets its threshold in every window, was worse on both and is kept
only as a check.

## Primary test

`shift = (after - before) / (after + before)`, from -1 (every call came
before) to +1. For each verified arrival with at least two calls, subtract
the mean shift of the 20 most similar quiet moments from other people's
clips (total calls, birds in view, position in the clip, clip length,
seconds heard; at most two from a person). Average within a person, then
over people. The p-value swaps each arrival for one of its own matched
moments, 5,000 times, two-sided. The interval resamples people.

**Pass:** p < 0.05, the 95% interval clear of zero, a difference of at least
0.10, and at least 40 people. Under 40 people the verdict is
"underpowered" whatever the p-value. Nothing is tuned on arrivals, so there
is no development half; the two halves of people are reported side by side.

From 338 quiet moments of 195 people the spread of a person's mean shift is
0.60, and their own mean is -0.12: calling thins out through a clip with
nobody arriving, which is why arrivals are compared with matched moments and
not with zero. The smallest difference the test would find eight times in
ten is about 0.29 with 40 people, 0.25 with 60 and 0.22 with 80. A shift of
0.25 is five calls after for every three before. **Smaller effects than that
will look like nothing here.** 144 candidate arrivals of 115 people and 36
decoys have been rendered.

## Also declared

- **Same clip.** The same test against quiet moments in the same clip, for
  arrivals that have one.
- **Checks** on the primary, all reported: no person heard (BirdNET below
  0.25); no person or food seen; exactly one bird joined by another; newcomer
  flew in; calls on both sides; background rising by less than 1 dB; the
  other counter.
- **Background.** The change in the quiet level after arrivals, against
  matched moments. A fall in calling is believed only if it survives the
  "background rising by less than 1 dB" check.
- **Approach.** The same index for the last 3 s before the moment against the
  seconds before those.
- **How calls sound**: width at half height, pitch, harmonic share and level,
  median after less median before, for arrivals with calls on both sides.
  Holm over the four, each also with loudness taken out.
- **Raptors.** The same index, tested only if ten or more people have a
  verified entry with calls; otherwise the counts are listed.

## What each outcome would mean

- **Less calling after.** An extra bird cannot cause this, and neither can a
  second caller covering the first. If the background check holds, crows
  already there (or the newcomer, if it was the one calling on its way in)
  went quieter.
- **More calling after.** Does not say who. The newcomer may be the caller,
  and one more bird is one more voice. It would be evidence that an arrival
  is audible, and no evidence that the bird already there responded.
- **No difference.** The interval says how large a change is ruled out.

In every case the arrivals are ones somebody filmed and posted, beside birds
in view. Crows outside the picture are heard and not counted, the species is
mostly unverified, and food put out by the person filming may bring the
newcomer and change the calling at once.
