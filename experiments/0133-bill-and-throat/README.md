# 0133 · Can bill opening and throat motion locate a caw?

**The combined detector missed its timing target and matched the human
reviewer's choice on 10 of 26 pairs.** The strongest lead is the visible gap between the
mandibles. Its average score rose near the sound, but the clip-level
evidence weakened after removing likely reposts.

![Mean audio level, bill opening and throat motion around the midpoint of 100 caws](timing.png)

## What we measured

The [plan](protocol.md) uses earlier judgments for development and holds out
new uploader groups. The 73 primary cases from 0132 provided 146 approximate
head centers, marked by an AI reviewer on midpoint frames. A tree classifier
uses these points to filter out bill-like shapes elsewhere in the image.
A path search connects candidate bills through 41 frames at 25 Hz. A bright
wedge between two dark lines supports bill opening. Excess pixel change
below the bill relative to the crown approximates throat motion. It can
also respond to turning, feeding, or camera shake. A visual audit of 50
positive central gap estimates found both clear open bills and errors on
branches, a tail, wings and background texture.

The combined score adds the two confidence-weighted signals. The scores
are relative measures, with zero for missing evidence. Sampling cannot
recover detail absent in the recording. The analyzer follows interpolated
5 Hz boxes, holding the end positions outside their range. Reviewers see
fixed crops without sound or detector overlays. The caw times come from
0126 and 0130. The audio trace uses 40 ms RMS bins from 700 to 4500 Hz.
Audio level itself never enters the visual score.

Of the earlier human reviews, 46 named one bird. The combined detector
matched 30, picked the other bird 11 times and abstained 5 times. The
0132 ranker matched 29. This was development data. We saved the
[method hashes](frozen.sha256) before measuring the new clips.

## Timing on new uploader groups

Excluding all 268 groups from 0132 left 159 candidate pairs and 561
single-bird events. We chose one event per uploader, prioritizing pairs.
For each of 104 single-bird events we compared a seven-frame mean at
the caw midpoint to the average of the same windows 320 ms earlier
and later. The exact two-sided sign test omits ties. Only the combined
test was primary. Individual p-values are exploratory and unadjusted.

| Signal | Higher during caw | Lower | Tied | p |
|---|---:|---:|---:|---:|
| Combined | 41 | 29 | 34 | .188 |
| Bill opening | 39 | 20 | 45 | .018 |
| Throat motion | 24 | 33 | 47 | .289 |
| Profile detection confidence | 42 | 38 | 24 | .738 |
| Audio level, timing check | 100 | 4 | 0 | < .001 |

The combined win rate among non-ties was 58.6% (exact 95% interval
46.2–70.2%). For 63 clips with varying bill scores and audio, mean
correlation with audio was .126 at the real time, −.053 and −.088
at the two shifts. Throat motion had mean correlation .003 at the
real time (59 clips). See [aggregate results](results.json).

**Post-hoc check.** Five uploader IDs shared very similar single-bird
footage. We compared tracks using five 32×32 grayscale thumbnails per
track and clustered events sharing a track with correlation above .95.
Keeping the first event by opaque ID per cluster gave 100 solo clips.
This screen can miss edited copies. The combined score went 38–28 with
34 ties (p = .268). Bill opening went 35–20 with 45 ties (p = .058).
Its mean was .131 centrally and .064 in the comparison windows. A few
strong responses can lift that average even with many uninformative clips.
A single visible bird may be silent while another calls off camera.

## Which bird called?

The 46 new pairs used a shorter five-detection tracking requirement. The
same post-hoc screen found one group of three likely reposts, leaving 44
distinct groups by this check. We preserved the original blind deck.
Mark repeats as Invalid. The screen also flagged one pair of similar
events in the 73 development cases.

One exploratory AI reading of seven muted frames per pair, recorded
before comparing predictions, yielded 16 single choices, 18 unclear,
8 neither and 4 invalid. The combined detector agreed on **7/16** (two
abstentions counted as misses), versus 8/16 for choosing the larger
midpoint box and 7/16 for the time-shifted score. Only one of the 46
met the original 0132 eligibility rules and it had no single AI choice.
This prevents a useful comparison with 0132. The AI reading is separate
from both human slots.

### First blind human review · 2026-12-15

All 46 responses matched the deck version and card IDs. One reviewer picked
A on 13 cards, B on 13, Neither on 11 and Unclear on 9. We checked the
frozen files and reproduced all 46 visual rankings from cached measurements.
The [aggregate score](human_first.json) counts abstentions as misses on the
26 A/B choices. These are agreements with a visual judgment, without
acoustic ground truth.

| Rule | Matched | Opposite bird | Abstained |
|---|---:|---:|---:|
| Bill and throat | 10 | 10 | 6 |
| Bill only | 10 | 6 | 10 |
| Throat only | 9 | 9 | 8 |
| Larger bird | 13 | 13 | 0 |
| Shifted ±320 ms | 10 | 11 | 5 |

Combined agreement was 38.5% (exact 95% interval 20.2–59.4%, p = .327
against 50%). When the detector chose a bird, it matched 10/20. The
real and shifted scores chose the same bird on 16 of the 19 cases where
both chose. Both 0132 and 0133 missed the one shared eligible case.
The planned 30 matching human choices are now out of reach on this deck,
even if a second reviewer agreed on every named bird.

Three additional checks help interpret the failure. Keeping the first
card in each likely repost group left 10 matches on 25 human choices.
The human and AI picked the same bird on 12 of the 14 cards where both
named one. The combined detector matched only 5 of those 12. It also
picked a bird on 7 of the 11 cards marked Neither. The ranking assumes
a visible caller and cannot reliably detect when that assumption fails.

## Reproduce locally

From this directory, with the local corpus, FFmpeg, 0126, 0129, 0130
and 0132 outputs available. The development review is expected in
`data/experiments/0132-audiovisual-caller/reviews/0132-first.json` under
the repository root. The measurement step uses the local environment
with Numba. These commands assume Linux with fork-based workers.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=../../pipelines/representation/.venv-birdnet/bin/python
/usr/bin/python3 inventory.py
/usr/bin/python3 clips.py
/usr/bin/python3 deck.py
sha256sum -c frozen.sha256
"$py" measure.py dev
"$py" measure.py pairs
"$py" measure.py solo
/usr/bin/python3 run.py
/usr/bin/python3 plot.py
/usr/bin/python3 inspect_tracks.py
"$py" -m unittest -v test_0133
```

The measurements, predictions and media stay in the ignored data directory.
Serve only its blind subdirectory. Open [reviewer one](http://127.0.0.1:8133/)
or [reviewer two](http://127.0.0.1:8133/#second) in a browser. Each person
should grade all 46 cards independently and export before seeing predictions.
One export gives an exploratory score. With two exports, only matching A/B
choices count. The scorer checks versions, roles and completeness, but
cannot verify that the reviewers worked independently.

```sh
python3 -m http.server 8133 --bind 127.0.0.1 --directory ../../data/experiments/0133-bill-and-throat/blind
# From a second terminal in this directory
/usr/bin/python3 grade.py ../../data/experiments/0133-bill-and-throat/reviews/0133-first.json
/usr/bin/python3 grade.py ~/Downloads/0133-first.json ~/Downloads/0133-second.json
```

## What changed

Keep caller ID experimental. Prioritize a bill-only timing replication on
independent, deduplicated side views. For a future paired test, require
both heads to be visible and both methods to accept the tracks before
selecting cards. This should make human review more informative. No field
or production behavior changed.
