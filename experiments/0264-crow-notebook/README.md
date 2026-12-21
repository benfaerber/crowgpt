# 0264 · Hear the contrast and the mistakes

Open the [self-contained local notebook](../../data/experiments/0264-crow-notebook/index.html).
It works from disk. No server, uploads or grading. On a checkout
without the local data, the results below remain readable.

1. Play the first two ledge comparisons. Both come from the same
   uploader and show different outcomes of the acoustic rule.
   Watch the motion of the bills and wings. The gold bracket
   spans the scored 450 ms. The dots show expected intermediate
   positions in frames meeting the threshold.
2. The two pavement and railing cases are from a separate visual
   screen. Several birds can call or move at once.
3. The audio-only example compares a marked juvenile on the
   same date in two recordings, with the original labels.
   Every pair is within 1 dB. Playback uses one gain per pair.
   The level shown is a digital band level from the original
   analysis. No microphone calibration or distance correction.

The clips have deliberately been selected to make interpretation
and failure easy to hear. The tests average over many more cases.
See [the band measure](../0254-between-harmonics/README.md),
[its visual check](../0255-visible-call-change/README.md),
[the separate wild timing test](../0260-cued-and-natural-timing/README.md),
[the forecast](../0261-ending-or-continuation/README.md) and
[the direction check](../0262-repeatable-handoffs/README.md).

## Local build

Run `examples.py` for the optional frame overview, `media.py` for
the sound and video selections and `run.py` to verify and bundle.
The visual clips start 600 ms before the analyzed audio window,
with measured stream offsets applied. Illustrations are scaled
and compressed. The estimates use the original decoded PCM.
Each rendered score is checked against the experiment. The
notebook generator tests media lengths, image dimensions, number
of tracks and decoded audio lengths. `check.cjs` uses the local
Playwright installation and Firefox to verify all five comparisons,
seeking, speed controls, the overlay and mobile layout offline.

**What changed.** The strongest and weakest examples can be
inspected alongside the full results. They carry no extra weight
in the evaluation.
