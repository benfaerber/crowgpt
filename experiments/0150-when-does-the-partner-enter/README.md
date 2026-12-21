# 0150 · Does the other crow anticipate the end?

**We found one clear early entry. We could not establish that a listener
predicts the length of the sequence.** In three further exchanges a reply
starts soon after the last note, before another beat would be due.

[Listen to all 18](http://127.0.0.1:8150/) · [Plan](PLAN.md) · [Results](results.json) · [Audio check](audit.json) · [Stereo search](../0151-stereo-entries/README.md) · [Forecasts](../0152-listeners-clock/README.md)

## Listen first

Start with clip 12, [XC935366](https://xeno-canto.org/935366), recorded by
Johannes Worona on 23 September 2024. The observer identifies Half Dome
and Necklace. The first four onsets arrive at about 0.22, 0.92, 1.62 and
2.33 seconds. Repeating the last interval projects a fifth at 3.04 s.
Necklace enters around 2.85 s. Half Dome’s fifth starts around 3.09 s,
roughly **240 ms after she starts**. This is consistent with joining an
ongoing rhythm. An interruption or a shared stimulus could also explain it.

The first four notes have left/right energy ratios from −1.84 to −1.61 dB.
The reply starts at −6.21 dB, matching the next answering note at −6.19.
The fifth note's tail returns to −1.61 dB. The level stays within 3.1 dB
of peak across the transition. Those checks use 200 ms channel samples
and a 50 ms smoothed level trace. They support two overlapping sounds.
Individual identities depend on the observer.

## Selection and comparison

One observer's Xeno-canto descriptions supplied the 28 named-pair
recordings in 0140 and 36 additional examples selected for a described
exchange. One starts with a Carrion Crow. The fixed [case list](cases.json)
codes the first count implied by the observer's vocabulary in 0139.
This is an empirical convention and gives no evidence for word meanings.

A single analyst pass by the assistant marked randomized spectrograms
with no visible ID, name, expected count or description. The same
analyst selected cases from text beforehand. There was no independent
rater. [Marks](marks.json) give first onsets, final offset, first reply
onset in hundredths of a second, quality and a note. They are visual
estimates. Clarity reflects repeated distinguishable sounds and readable
boundaries. It does not verify identity. A long pause can also separate
unrelated calls. Faint overlapping sources may be especially hard to see.

Of 64 examples, 8 were unresolved, 25 weak and 31 clear. The clear set
had 30 with an expected count and 28 agreed. Of those 28, 16 involved
the named pair. A reply had to arrive after onset two with at least three
A notes to test anticipation. Apply a 60 ms margin around final onset and
offset. The primary set contains 18 recordings on 15 dates.

| Group | Before last onset | During final note | After final offset |
|---|---:|---:|---:|
| Half Dome and Necklace | 1 | 0 | 12 |
| Other cases | 0 | 0 | 5 |
| Total | 1 | 0 | 17 |
| Including weaker count matches | 2 | 0 | 27 |

No primary case fell inside either uncertainty margin. Seven sequences
had three calls, seven had four and four had five. The median delay from
last offset was 3.915 s. Faster openings went with shorter delays in
16/41 same-count, different-date comparisons with unequal opening pace
(39%, descriptive 95% date bootstrap interval 0–71%). The comparisons
share recordings. Requiring opening differences above 60 ms gave 10/23.
Including weak marks gave 47.6% over 126 comparisons. Excluding the mixed
species exchange gave 37.1% over 35 comparisons. Pair and date dependence
and selection preclude a population estimate.

## An earlier decision than waiting for a missing beat?

As a follow-up, repeat A’s last interval once after its last onset. Three
replies followed a clear end and began more than 100 ms ahead of that
hypothetical beat. Fourteen came later. Compare the visual estimates to
local energy crossings halfway in dB between the intervening dip and
each peak, searching on either side of the dip.

| Clip | Visual gap | Level-based gap | Ahead of beat by level |
|---|---:|---:|---:|
| 61 | 140 ms | 160 ms | 390 ms |
| 29 | 150 ms | 210 ms | 150 ms |
| 14 | 190 ms | 200 ms | 340 ms |

The soft reply in 29 is least distinct. Arrival at the recorder can differ
from timing at a bird. A quick response could use the final sound itself.
No control here establishes intention, perception or a reaction time.

## Reproduce from the project root

Use existing data and the project environment. No network or new labels
are needed. The sheets reproduce the inputs to the fixed visual pass.
The report command also builds a standalone crow-timing.html under
the same ignored report directory. Save offline in the player downloads
this file with embedded audio and spectrograms.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0150-when-does-the-partner-enter
"$py" "$d/display.py"
"$py" "$d/run.py"
"$py" "$d/audit.py"
"$py" "$d/report.py"
python3 -m http.server 8150 --bind 127.0.0.1 --directory "data/$d/report"
```

**What changed.** Keep the four recordings as examples for checking
timing. Reserve claims about length anticipation for a comparison in
which a listener's response changes before the ending is available.
