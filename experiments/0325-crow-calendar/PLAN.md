# Do adult American Crow calls change with the breeding season and the time of day?

Written 2026-12-16. Recordings were counted, the detector was checked on
synthetic calls and on twelve spectrograms with no dates shown, and the call
measurements were looked at pooled over the whole year. No measurement has
been compared between seasons or hours.

Dates, places and clock times were written down by the recordist. Nobody
inferred them from the sound. That makes them the cleanest context labels the
project has, and no experiment has made them its main question.

## Recordings

| | In catalog | With measurable adult calls | People | Recorded both winter and breeding | Both dawn and day |
|---|---:|---:|---:|---:|---:|
| Development | 6,459 | 3,102 | 922 | 116 | 96 |
| Held-out | 5,136 | 2,248 | 848 | 106 | 89 |
| Second archive | 8,502 | 2,850 | 1,386 | 107 | 53 |

With about 106 people the held-out test should have a standard error near 0.09
units, judged from a dry run on shuffled dates. An effect of 0.25 would be
found four times in five. One of 0.15 would usually be missed.

Macaulay Library people are split in half by a hash of their name:
**development** and **held-out**. The **second archive** is kept whole for a
final check, with anyone who also appears in the Macaulay set removed.

Left out: exact audio duplicates (0220's decoded hashes), recordings the
begging, crowd or rattle scores were trained on, anonymous recordists, files
without a full date and place, places outside North America, and files whose
quiet stretches are digital silence.

## The two calendars

* **Season.** Day of year, moved by 3 days for each degree of latitude away
  from 42° N, so day 100 means the same breeding stage in Georgia and in
  Alberta. Stages at 42° N: winter 1 Nov – 14 Feb, pre-laying 15 Feb – 5 Apr,
  eggs and nestlings 6 Apr – 5 Jun, dependent young 6 Jun – 15 Aug, autumn
  16 Aug – 31 Oct. These dates come from general knowledge of the species and
  one light search, not from a nesting dataset. The search confirmed that
  laying starts far earlier in Florida than in the north and that new
  fledglings appear from May onwards in Massachusetts. Repeat at 0 and 4.5
  days per degree.
* **Hour.** Hours from sunrise at that place and date. Dawn is within one hour
  of sunrise. Day is at least three hours from both sunrise and sunset. Evening
  runs from two hours before sunset to one hour after. Macaulay gives the time
  the outing started, not the time of the recording, which blurs the contrast.

## What is measured

Calls are found by level in the 500–4,500 Hz band and measured within 10 dB of
their own peak. A call counts if it stands at least 15 dB above the local
background, has 100 ms of space on both sides, and falls in a three-second
window where BirdNET's unfiltered output puts American Crow first at 0.5 or
more and no other animal above 0.25. A recording needs two.

Five measures, each the median or mean of a recording, then averaged over a
person's recordings of one date:

1. **duration** (log2 ms, width 10 dB below peak)
2. **pitch** (log2 spacing of the harmonics, 350–900 Hz)
3. **harshness** (1 minus the periodicity of the waveform)
4. **spacing** (log2 time between call onsets inside a bout)
5. **calls per bout** (log2, complete bouts only)

The share of recordings with a rattle-like window (0213's score above 4) and
the crowd score (0109) are reported beside them. They describe repertoire and
company rather than how a caw is delivered.

**Adults.** Recordings and windows at or above 0111's begging threshold (−2.00)
are dropped. 0111 measured that threshold at about 69% recall and 21% false
alarms on archive files, so it leaks. The season test therefore also stops
before the first fledglings, which removes dependent young by the calendar and
not by a score.

## Primary test

Breeding adults before fledging (15 Feb – 20 May, latitude-adjusted) against
winter (1 Nov – 14 Feb), **inside the same person's recordings**.

At most six recording days per person and season, so nobody carries the
result. Regression on person-centred days, adjusted for five things about the
recording: call level above background, crowd score, length of the file, and
the periodicity and brightness of its quiet stretches. Effects are in units of
the spread between winter recording days. Intervals resample people 5,000
times. The p-value shuffles season among a person's own days 10,000 times.

*Development* picks **one** of the five measures: the largest effect relative
to its standard error, skipping any whose background bias (below) is more than
a third of its effect. *Held-out* scores that measure once.

**Pass:** same sign as development, at least **0.20** units, interval excluding
zero, p < 0.05, and background bias under a third of the effect.
**Confirmed** if the second archive then gives the same sign with p < 0.05.

## Controls

* **Positive control.** The share of recordings the begging score fires on must
  be at least 10 points higher with dependent young than in winter, within
  person, interval excluding zero, and at least twice the change in crow-free
  windows of the same recordings. If this fails, nothing else is read.
* **Same call, other background.** 300 loud bouts from development recordings
  are laid over crow-free winter and breeding-season backgrounds (and midday
  and dawn ones) from other recordings, at matched levels and at the levels
  seen in each season, then run through the same detector, BirdNET gate and
  adjustment. The calls are identical, so any difference is the instrument.
* **The recording itself.** Level, crowd, quiet periodicity and brightness are
  put through the same within-person contrast.
* **Embeddings.** A classifier trained to tell breeding from winter on crow
  windows, against the same on crow-free windows.
* **The screen.** Begging score against the age the observer recorded, where
  one did.

## Secondary, declared now

1. **Dawn against day**, all year, same procedure, adjusted also for two yearly
   harmonics of date. Own choice of measure, same pass rule.
2. All five measures in both halves and the second archive, Holm over five.
3. The yearly curve: two harmonics per measure fitted on development people,
   then scored as a single column in the other sets, Holm over five.
4. Evening against day. One-crow recordings only. No begging screen. No
   adjustment. Same person and same half-degree square. Same person and the
   winter directly before that spring. Rattle share by stage.

## What the outcomes would mean

* **Passes and is confirmed:** adult calls carry the season. Any context test
  that does not balance date is suspect, and date should be given to the model.
* **Passes in Macaulay only:** a lead tied to one archive.
* **Fails with a narrow interval:** a caw sounds the same in January and April
  to within the reported size. Season can be ignored for adult calls.
* **Fails with a wide interval:** too few people recorded in both seasons.
  The smallest effect that could have been seen is reported.
* **Positive control fails:** the pipeline is broken and nothing is claimed.
