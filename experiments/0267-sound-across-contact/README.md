# 0267 · Does the sound rise at insertion and fall on withdrawal?

**The pattern did not repeat.** The planned combined change was
+.005 dB, with four of nine uploaders in the expected direction
(one-sided exact sign flip p = .50). The interval is wide enough
to include substantial positive and negative effects.

[Plan](PLAN.md) · [Results](results.json) ·
[Prior observations](../0265-contact-duration/README.md) ·
[Muted review](../0266-unseen-moments/README.md)

Of 11 visually eligible insertions, one had a constant audio track.
The remaining ten came from nine clips and nine uploaders. Average
events per clip, clips per uploader and uploaders equally. Compute
the change from 50–350 ms before to 50–350 ms after each edge, with
the stream timing correction from 0253. Bootstrap whole uploaders.
Run `run.py` after 0266 with the local acoustic models available.

| Change in level | dB | 95% interval |
|---|---:|---:|
| At insertion | +.825 | −4.43 to +5.65 |
| At withdrawal | +.814 | −6.34 to +7.91 |
| Half of insertion minus withdrawal | +.005 | −5.45 to +5.59 |

Four events had both expected directions. Shifting marks by −125
or +125 ms gave +.54 and −.40 dB. Restricting to durations of at
least 375 ms gave +.65 dB. Isolated insertions gave −.64 dB.
One soundtrack was considerably shorter than its video although
the event had audio coverage. Excluding it left eight uploaders
and +1.82 dB (−2.97 to +7.13). The corresponding combined change
in strong extra bands in the full sample was −.040.
The sample is small, can share birds with the original observations
and cannot determine who is vocalizing.

**What changed.** Stop using this level pattern as evidence about
bill contact. Retain the visual marks. The separate
[display comparison](../0255-visible-call-change/README.md) concerns
a broader behavior and a different acoustic measurement.
