# 0442 · Can sound match a wild rook nest on different days?

**Yes for ranking known nests. The larger test missed our
target and had a strong location cue.** The true nest beat
66.3% of its rivals at site A, where the level and microphone
control reached 68.9%. At B the same sound model beat 80.6%,
well ahead of the control, but we have only two days there.
The original study found distinctive calls of individual
females. The labels here are **nest positions**.

[Plan](PLAN.md) · [Site A](site_a.json) · [Site B](site_b.json)
· [Has it been heard before?](../0443-new-or-returning/)
· [One example](../0445-follow-the-voice/) ·
[Short excerpts](../0450-opening-the-call/)

## What the model got

Use the [0354](../0354-rook-timing/) selection of all wild
nest calls with a named nest at two sites, before the original
authors' subsequent filters. An observer selected clear calls,
often following a single bird. Treat each marked call on a
later date as a query. For each **earlier** date, train a
fresh [0343](../0343-voice-check/) classifier on that day
alone. The full list of nests on that earlier date is eligible,
including nests absent from the query day.

| Coverage | A | B |
|---|---:|---:|
| Stereo recordings / days | 17 / 11 | 2 / 2 |
| Named calls / distinct nests | 993 / 44 | 303 / 20 |
| Earlier / later date combinations | 55 | 1 |
| Nests recorded on more than one date | 21 | 9 |
| Nest and date pair combinations | 60 | 9 |
| Queries with a match, including repeated uses | 635 | 92 |
| Of these, correct first choice | 226 | 28 |
| Additional queries with no possible match | 4,484 | 78 |

Across both sites every extracted call had a unique waveform
hash, also distinct from the captive examples. In each recording
the mean level peaked at the marked position versus ±250 or
±500 ms. Each call had a nearby 160 ms unmarked control on the
same channel. Some gaps recur. See [A checks](audio_a.json)
and [B checks](audio_b.json). All recordings used 48 kHz,
16-bit samples. Site letters match 0354, independent of the
letters used for captive colonies.

## How high did the real nest rank?

For each query with a match, compare its score for that nest
with each other score. Credit half for ties. Average over
queries for each nest and day pair, then day pairs per nest,
then nests. First choices and the uniform baseline below
use the same weights. A bird can dominate raw call counts
but counts only once in the final average.

| Method | A rank | B rank | A first | B first |
|---|---:|---:|---:|---:|
| Embedding and spectrum | 66.3% | 80.6% | 34.6% | 40.7% |
| Uniform | 50.0% | 50.0% | 15.1% | 7.7% |
| Channel and levels | 68.9% | 64.0% | 20.9% | 15.1% |
| Duration and its powers | 55.9% | 53.4% | 15.1% | 15.2% |
| Unmarked background | 54.6% | 45.2% | 17.7% | 2.5% |
| Spectrum alone | 67.3% | 75.3% | 36.4% | 25.8% |
| Embedding alone | 65.4% | 77.5% | 35.9% | 26.1% |
| First microphone fixed | 69.2% | 76.9% | 38.0% | 24.1% |
| Middle 200 ms | 68.5% | 77.7% | 37.2% | 31.6% |
| First call per query nest per day | 65.9% | 84.3% | 34.0% | 33.3% |
| First call per training nest | 62.6% | 70.6% | 22.0% | 21.8% |
| Require three training calls | 67.5% | 85.3% | 39.8% | 43.5% |
| Train on later day instead | 71.1% | 82.9% | 31.6% | 45.8% |

Use the loudest band-limited channel on each call except for
the fixed-microphone check. The level control gets both
received levels and the channel choice. The main model gets
relative spectral levels and a level-normalized embedding.
Both can retain location or orientation cues.

Under 19,999 shuffles of whole groups within day, keeping
each reassignment the same whether used for enrollment or
testing, none reached the primary rank at either site.
Including the observation gives 1/20,000 each. The central
95% ranges were 42.1–58.3% and 35.8–64.7%. This tests
interchangeability across nest positions. A scored above
half for 17/21 nests and B for 8/9. We required ≥70% and
a tail ≤.05 at **both** sites, so the combined test failed.

## Who was competing?

If only the rivals present on both days count in scoring,
A drops to 60.7% (17 nests), B to 80.2% (nine). If rivals
need only be in the same tree, A falls to **57.9%** (18),
B to 74.2% (three). The classifier still sees all training
nests. Fewer rivals and different nests can contribute to the
changes. In particular we cannot attribute the entire fall
to geometry. Separating position from voice needs recordings
of the same birds in different places.

Run `python wild_audio.py`, then `python run.py` in the
representation environment. Both take an optional `--site A`
or `--site B`. This requires 0354's table and local audio.

**What changed.** Keep spatial controls and a separate test
for previously unheard nests before using any first choice
to infer a bird's identity in a colony.
