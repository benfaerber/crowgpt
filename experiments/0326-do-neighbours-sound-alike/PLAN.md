# 0326 · Do American Crows that live near each other sound alike?

Written and committed before any similarity between places was computed.
Counting recordings and pairs, and testing the call measurements on sounds
with known answers, happened before and during the writing of this plan.

## Question

If crows learn calls from family and neighbours, two recordings made by
**different people** in the same neighbourhood should sound more alike than
two recordings made far apart. Is that so, once microphones, background
sound, season, archive and file format are accounted for? The answer says
whether a call model trained in one place can be read in another, which
matters for the one family recorded in Utah.

## Data

Located, dated American Crow recordings in `data/corvid.db`: the Macaulay
Library (archive A), a second archive (archive B) and Xeno-canto (archive C,
too small to test alone, used only in the pooled drift table).

Before any audio: 20,774 recordings, 5,797 people. Pairs of different people
under 5 km apart, recorded more than two days apart and within 45 days of
the same time of year: 2,759 person pairs in A and 6,910 in B.

**Left out, in this order.**

1. No date, no coordinates, no recordist, outside the species' range.
2. Archive B locations that are hidden, or not known to within 2 km.
3. Recordings with no BirdNET American Crow detection at 0.5 or more, or with
   any Fish Crow detection at 0.25 or more. Fish Crows are the neighbour most
   likely to be filed under the wrong name, and they live only in the east.
4. Copies: equal decoded audio, or a matching loudness trace between
   recordings made within 50 km and two days of each other. One is kept.
5. Recordings with fewer than three isolated calls.

**People.** Accounts with the same normalised name are one person, across
archives. Two accounts found within 1 km of each other on the same day, on two
or more days, are also treated as one person, because couples and friends
record the same birds together. Pairs of recordings within two days of each
other never count as near pairs.

## Measurements

Work at 16 kHz on the 20 seconds holding the most isolated calls. A call is
the stretch within 10 dB of a loudness peak in 700–4,000 Hz, 80–800 ms long,
at least 15 dB over the recording's floor, with quiet on both sides, and
inside an American Crow detection that no other corvid shares.

Seven measures that a microphone's tone cannot easily change:

1. length of the call (log)
2. where in the call the loudest moment falls
3. spacing between harmonics, that is, pitch (log)
4. change in pitch from the first third to the middle third
5. change in pitch from the middle third to the last third
6. how far the harmonics stand above the valleys between them
7. time between the starts of successive calls (log)

A recording's value is the median over its calls. **Conditions** are then
removed by ridge regression fitted on other people: the spectrum of the quiet
gaps in the same file, the noise level, the calls' level above noise, file
format, hour, and season as two harmonics. Values are put on a common scale
within each archive.

A **node** is one person, one place (about 2 km) and one quarter of the year,
averaged over that person's recordings there. No person has more than six.

**Similarity** of two nodes is the product of their standardised values
averaged over the seven measures. Its average over many pairs is a
correlation: zero means knowing one crow's call says nothing about the
other's, and 0.10 means that a shared location accounts for about a tenth of
the variation between recordings.

## Split

The map is cut into blocks of 2° by 2.5°. A hash puts about 35% of blocks in
development and 65% in the held-out set. A person belongs to the half holding
most of their recordings, and their recordings elsewhere are dropped. Every
setting is chosen on development, or on synthetic sounds. Held-out is scored
once.

## The one primary test

**Δ = mean similarity of near pairs (under 5 km) minus mean similarity of far
pairs (over 500 km)**, different people, same archive, same quarter. Each far
partner has the same format as the near partner it stands in for, and is
itself someone with a near neighbour. Every person counts equally. Both
archives are pooled, with pairs only inside an archive.

The interval resamples blocks of the map, so every pair in one city moves
together. The p value shuffles whole people among places.

It passes only if all of these hold on held-out data:

1. Δ is at least **0.03**, its 95% interval excludes zero and p < 0.05.
2. Δ is larger than the same quantity for **borrowed calls**, with the 95%
   interval of the difference above zero. A borrowed call comes from a random
   recording far away. It is mixed into the quiet gaps of the local recording
   at the local signal level, then detected and measured by the same code. Any
   resemblance between neighbours' borrowed calls comes from the background.
3. Δ is above zero in archive A and in archive B separately.

## What each outcome means

- **Passes:** crows have local or regional ways of calling. Models should be
  checked on local birds, and Utah calls compared with Utah calls.
- **Null with an upper bound under 0.05:** place accounts for less than a
  twentieth of the variation in these measures. A model trained elsewhere does
  not need a regional version for them.
- **Interval reaching past 0.05 but not passing:** undecided.

A pass would not show learning. Relatives live near each other and share
bodies as well as habits, and neighbours can be the same birds.

## Secondary, Holm-adjusted together

- S1 **Neighbours beyond region:** under 5 km minus 25–200 km.
- S2 **Region beyond continent:** 25–200 km minus over 1,000 km.
- S3 **Embedding view:** Δ for BirdNET embeddings of the isolated call, cut out
  and centred in silence, minus Δ for equally long pieces of the quiet gaps
  cut and centred the same way.
- S4 **Call-type drift:** do the shipped call-type head's scores differ between
  regions of the continent after season, format, noise and signal level are
  removed? The p value shuffles people among regions. The same scores on
  crow-free windows of the same files are the control.

## Described without a test

Similarity against distance in seven bins. Each measure on its own. Pairs
under 1 km left out (possibly the same birds). The coastal Pacific Northwest
left out (its crows were a separate species until 2020). The same person at
the same place on different days, as a yardstick for how large Δ could be.
A planted accent of known size, as a check that the method can find one.
