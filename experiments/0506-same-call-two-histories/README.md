# 0506 · The same call, two histories

**Listen to the source excerpt for a shared test and see
how two zebra finches responded to that file.** Or follow
a single bird's responses to the same 80 files when an
old rule returns. Open the [local notebook](../../data/experiments/0506-same-call-two-histories/index.html)
after building. Data, recordings and compiled page remain
in the ignored folder.

## What to try

* The first example is birds 04 and 05, both learning
  to wait for begging on their respective test days.
  Select any of the 50 shared filenames to see each
  bird's decision and trial number. The two sets have
  the same size. Bird 04 waited twice as often on Tet
  as on aggression, 20 vs 10. Bird 05 went the other
  way, 11 vs 23. Yesterday's targets explain the two
  preferences in this example. Also [inspect the miss](../../data/experiments/0506-same-call-two-histories/index.html#miss).
* [Other voices](../../data/experiments/0506-same-call-two-histories/index.html#voice)
  keeps only named voices where the combination with
  that call type was never eligible in either bird's
  records. [Two older rules](../../data/experiments/0506-same-call-two-histories/index.html#older)
  requires both birds to have earned food on both types
  at least two days earlier, in opposite orders. These
  smaller views reuse birds, recordings and tasks.
* [Overnight](../../data/experiments/0506-same-call-two-histories/index.html#overnight)
  shows a selected bird in a separate experiment. It
  interrupted 38/40 former exceptions and 1/40 stable
  files at first return. Toggle between four stages to
  see how much things change for **the same recordings**.
  Each cell opens the two full histories for that file.
  See [0507](../0507-eligible-without-food/) on the reward
  flag, including one eligible wait on return with the
  flag off. No claim about actual consumption.

## What's in the audio?

There are 615 different recordings. The player uses the
first 650 ms or the available length, whichever is shorter.
126 are truncated. Each excerpt is a channel average at
44.1 kHz, scaled to half peak and faded for 110 samples
at each edge. The image uses a 529-sample Hann window,
1,024-point transform, bins 0–232, and 55 dB range below
each excerpt's peak. The time scale tracks the displayed
duration. The trial itself used a longer stimulus with
multiple calls. We lack the rendered playback waveforms.

| Selection | File uses | Unique names | Located | Distinct sources | Checked spectra |
|---|---:|---:|---:|---:|---:|
| [Yesterday](../0499-same-sounds-different-history/) | 488 | 466 | 414 | 320 | 0 |
| [Other voices](../0502-transfer-across-voices/) | 22 | 22 | 21 | 17 | 0 |
| [Older](../0503-two-older-rules/) | 584 | 322 | 309 | 275 | 0 |
| [Overnight](../0497-the-missed-reward/) | 80 | 80 | 80 | 67 | 40 |

Use the inferred opening index from [0500](../0500-whats-in-a-filename/).
Where the stimulus name also has a reference spectrum,
the builder checks the opening against every alternative
from the same voice and call type using [0498](../0498-the-first-recording/).
All 40 available checks agree. The page reports the
two best correlations for each of those. Missing matches
stay silent and visible in the scores.

## Rebuild and verify

Run `python run.py` after 0497–0503 using the scientific
environment for 0498 with Pillow and WebP support. An
optional `credits.json` in the output folder lists pairs
of titles and HTTPS links. No remote assets. The builder
checks choices, counts and assignment estimates against
earlier results.

`python verify_audio.py` reads the output back, resolves
1,174 entries, opens each image and compares all audio
to the original data. All 615 clips agree within one
16-bit step outside the fades. `node check.cjs` exercises
the page with the local browser testing package in promo.
The offline check passed for 1,094 paired entries, all
320 overnight stage selections, 11 widths, keyboard
controls, two playback speeds and navigation links.

**What changed.** The matched decisions and the selected
individual case can now be inspected file by file, with
explicit confidence in the inferred opening and a separate
record of interruption and reward.
