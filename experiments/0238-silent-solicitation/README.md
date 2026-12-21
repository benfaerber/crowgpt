# 0238 · Watching for a directed gape

**24 clips show a directed display.** In 22 there is also time when
the same apparent bird remains in view without displaying. These come
from 19 uploader groups. The display marks were fixed without listening.
They support a test of sound against movement in [0239](../0239-voice-and-gesture/README.md).

[Plan](PLAN.md) · [Detailed reading rules](RULES.md) · [Anonymous times](marks.tsv) · [Audit](results.json)

## Building the sample

The [0129 index](../0129-dense-video-index/README.md) covers 5,550
videos. Of 5,488 with an audio path, sufficient duration and a readable
visual index, 4,770 showed a bird clearly enough for screening. Rank
one-second scenes and bird crops by CLIP similarity to directed gaping
and bill contact relative to ordinary activity and flight. Add weight
for multiple birds and for size. Mix the top 200 by visual and caption
criteria with 31 further strong caption hits, shuffle and hide the
identifiers. Captions can reflect sound, and a few are baked into the
video. No acoustic model, score, spectrogram or audio event supplied the
selection or timing.

One AI reader viewed eight stills per clip, then inspected crops from
82 clips at 2 Hz plus [64 additional grids](extra.tsv) at 2–10 Hz.
About 31 minutes received this closer review. The second pass includes
hard negatives, apparent hand feeding and atypical species. Obvious
reposts did not get multiple readings. Only the marked intervals are
labeled. A boundary can easily be off by a quarter second or more.

| Reading | Clips | Active seconds | Comparison seconds | Clips with both |
|---|---:|---:|---:|---:|
| D · directed display | 24 | 217.10 | 177.75 | 22 |
| P · plausible or ambiguous | 20 | 83.70 | 146.00 | 20 |
| C · other activities | 19 | — | 271.30 | 0 |
| H · nestlings or human interaction | 10 | 54.30 | 45.25 | 7 |
| X · outside scope | 9 | — | — | 0 |

Of the 22 paired D clips, 19 keep the second bird in view throughout
the comparison and 18 have at least one apparent bill contact. Eight
had appeared on earlier sheets for other questions. One uploader
contributed four clips, the other 18 contributed one each. Uploader
hashes can fall back to a clip ID if metadata are absent. They offer
partial protection against repeat birds. They cannot establish
independence or identity. Some birds visibly have hooded plumage.
No age, parentage, species or food transfer is assumed. The sample
was enriched for visible interactions and gives no population rate.

## Reproduction

Use the video-index environment offline for `silent.py`, then the
representation BirdNET environment with Pillow and ffmpeg for
`sheets.py` and `closer.py`. The first script reads the stored index
and local text encoder. The next two render silent sheets. To repeat
a targeted view, pass one or more comma-separated rows of `extra.tsv`
to `closer.py`. With the deck and times in place, `run.py` checks the
ordered clip digest, the frozen marks, interval order, duration, frame
coverage and earlier-sheet overlap. The local deck links anonymous
numbers to videos. The readable table records the reader's decisions
and is the input for acoustic analysis. These are single-reader labels.

**What changed.** The archive now has independent timing labels
for a visual behavior. Use them to ask whether a sound accompanies
the display and to train a detector from gestures alone.
