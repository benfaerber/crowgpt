# 0516 · The low band fails on a different sensor

**41% correct** on 263 clean segments, weighting pairs
equally. The fixed 12–23 Hz contrast from the crow work
misses the 60% target. The typical low-frequency level in
these particular example files is close to what one would
expect from rounding to 16 bits. It would be a mistake to
treat this as a test for an absence of movement.

[Plan](PLAN.md) · [Levels and pair results](results.json)
· [Segment audit](../0395-separate-pairs/README.md)

### The channels

Eight consecutive 15 s excerpts of separate zebra finch
pairs, 24,414 Hz. Body vibration channels 0 and 1, followed
by room microphones. Use the first room channel for
reference. Filter within each excerpt. All 16 channels
across pairs enter the study once. Annotators used the body
sensors to identify speakers, so agreement in vocal bands
is partly built in. Short segments can be parts of song.

Take the 277 clean marks on body channels that agree with
the named bird index. Require .5 s around each onset. The
263 remaining segments had a median length of 52 ms. Apply
the 0512 contrast to both sensors. Award a win if the
caller has the larger rise, with half credit for ties.
Average within pair, then across pairs. Flip each pair's
difference from .5 independently, keeping all its marks
together. Upper tails include ties. This assumes symmetry
and independence between pairs.

| Measure | Mean pair score | Pairs >50% | Tail |
|---|---:|---:|---:|
| 12–23 Hz, clean | .410 | 2/8 | 250/256 |
| Omit ±.5 s around full-scale samples | .420 | 2/8 | 248/256 |
| All usable body labels | .462 | 2/8 | 226/256 |
| Clean with .2 s break | .410 | 2/7 | 100/128 |
| 12–23 Hz level alone | .550 | 6/8 | 32/256 |
| 25–50 Hz contrast | .372 | 1/8 | 252/256 |
| 400–700 Hz contrast | .664 | 7/8 | 6/256 |
| 700–3,200 Hz contrast | .712 | 7/8 | 2/256 |
| 700–3,200 Hz level alone | .921 | 7/8 | 2/256 |

Per-pair counts in file order were 9, 38, 7, 96, 10, 21,
56 and 26. Giving equal weight to each participating bird
gave .413 on the primary test. By sex in the accompanying
channel list, .539 for 48 female segments and .334 for
215 male. These are uneven samples of speakers and call
classes. Other offsets (±20 to 200 ms) gave .385–.478.
The low-band mean ratio was .913 on the labeled sensor
and 1.036 on the other.

### Does this file carry such a low frequency?

In nominal PCM steps, the median 20 ms RMS in the low
band near calls was .0075 on the labeled body sensor and
.0069 on the other. In the vocal band it was 9.07 and
2.75. The sensor circuitry has a high-pass, and subsequent
signal processing can matter.

An ideal uniform rounding error of width one step has
variance 1/12. Spread over the positive Nyquist interval
this gives −51.66 dB per Hz relative to one step squared.
Using half-second Hann windows, median Welch estimates
in 12–23 Hz range from −52.3 to −48.8 dB on the body
channels. Mean Welch estimates on the eight channels
that never hit full scale are all near −52 dB. The other
eight have 1–795 full-scale samples and higher mean power.
This is consistent with filtering and bursts of clipping.
It does not establish the actual processing chain.

The high-band level alone agreed with every label in seven
pairs but only 14/38 in the second. Agreement can result
from gain differences when one voice dominates. The next
check should use the room signal.

Run `python run.py` with the 0512 packages, 0395 short
tables and their associated seven-channel recording.

**What changed.** Stop treating the 12–23 Hz level as a
cue that transfers between devices. Check the recording
floor first. For the higher band, compare actual waveforms
after removing gain.
