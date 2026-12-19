# 0624 · Can the generator be told where a crow is from?

**Yes, as far as anything short of training can say. Each region has enough
bouts, and the generator's codec keeps the regional voice.** A call that
has been through CrowGPT2's codec and back still tells West from East 82.0%
of the time, against 84.1% for the same call untouched: a loss of 2.1
points (0.5 to 3.7). Utah has too little for a token of its own, so "a Utah
crow" would be the interior West's.

[Plan](PLAN.md) · [Results](results.json)

Ben, 2026-12-19: "Possible to add region to crowgpt? So I can be like make
an alarm call of a Utah crow."

Not audited: one session wrote and ran this. Nothing was trained and
nothing was generated.

## Part 1: is there enough to teach it?

The generator's American Crow training bouts (`bouts-6s`, 66,591 bouts from
17,418 recordings), by 0326's six regions. "Called alarm" is a head's
guess, not ground truth.

| Region | Bouts | Recordings | Recordists | Called alarm |
|---|---:|---:|---:|---:|
| California | 3,923 | 1,284 | 516 | 2,143 |
| Interior West | 3,711 | 1,081 | 506 | 2,041 |
| Pacific Northwest coast | 5,854 | 1,395 | 543 | 2,471 |
| Midwest | 6,456 | 1,920 | 681 | 4,101 |
| South | 12,970 | 4,798 | 1,326 | 7,371 |
| Northeast | 20,040 | 5,853 | 2,043 | 11,824 |
| Off the map, or no place given | 1,164 | 86 | 37 | 584 |
| Not in the catalogue now | 12,473 | 1,001 | | 1,429 |
| **Utah alone** | **233** | **73** | **36** | **123** |

0021 measured what a prefix token needs: about 2,000 bouts bought usable
control of call type, 1,000 a hint and 272 nothing. Every region is over
that line. Utah is not, and 0623's audit found every part of the interior
West leaving the East-to-California line the same way, so the interior
West's token is the honest stand-in for it.

**"Alarm call" is nearly the default.** The head calls 77% of the bouts it
labels alarm: 85% in California and the interior West, 91 to 94% in the
East, 62% on the Northwest coast. Asking for an alarm call of an interior
West crow mostly asks for an interior West caw.

## Part 2: does the codec keep the regional voice?

4,127 recordings: every West and Pacific Northwest one in 0349's set and
2,000 East ones drawn with a fixed seed. Each recording's same three calls,
six ways, read by 0349's model taught on other recordists' untouched calls.
Balanced, a recordist one vote, intervals from resampling recordists. A
coin is 50% for West or East (3,423 recordings) and 17% for six regions.

| Version | West or East | Lost | Six regions | Lost |
|---|---:|---:|---:|---:|
| The stored fingerprints | 84.1% (82.5 to 85.6) | | 52.4% | |
| again: untouched, my copy of the path | 84.1% | | 52.4% | |
| resampled: 16 to 24 kHz and back | 84.1% | 0.0 (−0.3 to 0.3) | 52.7% | −0.4 |
| **codec: CrowGPT2's, finetuned decoder** | **82.0%** (80.2 to 83.6) | **2.1** (0.5 to 3.7) | **47.3%** (45.2 to 49.3) | **5.1** (3.2 to 7.2) |
| frozen: the stock decoder, as CrowGPT1 | 80.6% | 3.5 (2.1 to 4.9) | 46.0% | 6.3 (4.3 to 8.3) |
| five: the first five codebooks only | 80.5% | 3.6 (2.0 to 5.3) | 45.7% | 6.6 (4.5 to 8.8) |
| envelope: noise shaped to the loudness | 50.0% (49.7 to 50.3) | 34.1 | 16.8% | 35.5 |

By the plan's bars:

- **The check works.** My copy of the embedding path reproduces the stored
  fingerprints to the last digit (largest difference 0.0), and shaped
  noise falls to a coin on both questions.
- **The codec carries it.** The loss is under 5 points, its interval stops
  at 3.7, and the codec is over 75%.

Of what the untouched calls show above a coin, the codec keeps 94% for West
or East and 86% for six regions. The five codebooks the generator actually
learns keep 89% and 81%. Ranked instead of counted, West from East goes
from 0.935 to 0.911 through the codec and 0.892 through five codebooks.

Not planned: the Northwest coast, which this model is never taught, is
called western in 95.5% of its 704 recordings untouched, 95.2% through the
codec and 95.7% through five codebooks. The finetuned decoder keeps a
little more than the stock one (1.4 points, and the fingerprints sit
closer to the originals: median cosine 0.972 against 0.961).

## What this does not show

- **That a trained generator would use the token.** The gate says the
  tokens can say where a crow is from. Whether a model learns to say it on
  request is a training run and a judged test.
- **That what it would learn is the bird.** 0349's audit found sounds with
  no crow in them tell West from East 60% of the time. A region token can
  pick up the place's background as well as the voice. The generator's
  microphone token exists to hold that, and a judged test should pin it.
- **Anything about Utah**, or about what a head's "alarm call" is.
- **Other codecs.** Only EnCodec at 6 kbps was tried, because that is what
  the released models speak.

## What changed

- **The answer to Ben is yes**, with two corrections to the request: Utah
  becomes the interior West, and "alarm" is the head's default caw.
- **A region token is worth a training run**, which this did not start: it
  needs the GPU and Ben's word. It follows the microphone token exactly
  (`crowgpt/src/crowgpt/channel.py`): a file mapping each recording to one
  of six regions or "unknown", one more prefix slot in `Vocabulary`, the
  token spliced in by `Batcher` at training time so nothing is re-encoded,
  and `region=` on the `Sampler`.
- **The judge for that run exists and its ceiling is known.** 0349's model
  on BirdNET's fingerprint, taught on real calls: do calls made with the
  West token score West more often than calls made with the East token,
  with the microphone token pinned. Real calls through the five learned
  codebooks score 80.5%, so that is the most a perfect generator could
  show. Set the bar before sampling.
- No change to the released models or the page.

## Running it

With `crowgpt/.venv`, low priority: `codeccheck.py` (made-up sounds and
fingerprints, 20 checks), `throughcodec.py` (the listening, 35 minutes on
four processes, CPU only with the card hidden, reports as "0624 calls
through the codec"), then `run.py` (two minutes).
