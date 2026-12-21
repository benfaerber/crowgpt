# 0200 · An early sound can make the opener seem to stop

**Moving only B changed the detected continuation rate from 47.6% to
29.9%.** The A waveform and its future were unchanged. The detector
also loses examples selectively, so even a perfectly repeated rate
among survivors could be misleading.

Select one regular, internally similar American Crow train per eligible
stereo file in [0160](../0160-rhythm-across-pauses/README.md). Sample
entry phase and relative level from matched 0199 American Crow entries.
Combine with another recordist's train at that phase and again at
1.6 s. The 1,859 files gave 1,854 continuing and 1,859 ending
opportunities. Compare the same sound at two offsets in both natural
channels and idealized opposite panning. Some stereo files contain
essentially the same signal on both channels. This is a failure test
for analysis of overlapping sound, with no way for A to react.

| Natural channels | Early | Delayed |
|---|---:|---:|
| Eligible, known to continue | 53 | 101 |
| Continuation detected in these | 44 | 99 |
| Eligible, known to end | 94 | 109 |
| Further event detected in these | 0 | 1 |
| Overall detected rate | 44/147 | 100/210 |

Of 50 known continuing cases with both prefixes and B identified
in both conditions, 41 appeared to continue early versus 48 delayed.
The estimated average onset delay was +2 ms among 38 where both next
events matched the known onset within 100 ms. Including all 40 with
some next event in both, it became +21 ms. Opposite panning still
produced 36.2% versus 50.1% overall. These values cannot be subtracted
directly from the natural study. Source geometry and levels vary.

Run `overlay.py` then `run.py` in the BirdNET environment after 0160
and 0199. [Design](PLAN.md) · [All estimates](results.json)

**What changed.** The apparent stopping effect in 0197 is within the
scale of measurement errors alone. Seek independent visual evidence
and test a detector that can track simultaneous sounds.
