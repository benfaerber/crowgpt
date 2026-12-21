# 0157 · Do calls vary more with several birds in view?

**No clear increase across the corpus.** An apparent increase within
clips became small in the few examples that passed both visual and
acoustic review. We cannot exclude a real effect.

[Plan](PLAN.md) · [Counts](results.json) · [Paired checks](audit.json) · [Methods and reproduction](../0156-solo-and-exchange/README.md)

## Independent visual evidence

Start with the 6,457 video triplets from 0154. Join 6,024 to readable
0129 video intervals without an internal cut. Require at least three
sampled frames at 5 Hz and a tracked bird in every frame. Use tracks
with score threshold 0.6 and minimum length three. Count exactly one
bird or at least two in 80% or more of frames. The tracker can bridge
short gaps. This leaves 1,781 single and 2,129 multiple windows across
607 clips from 399 uploaders. In 50 clips with an unambiguous earlier
muted count near eligible windows, 47 counts agreed after collapsing
to one or several. These are selected examples.

Use the mean relative loudness variation of the latest three pulses.
Average windows within clip, then clips within uploader for each condition.
Use 5,000 shared exponential uploader weights for 95% intervals. Uploaders
can occur in both groups.

| Several minus one | Difference | 95% interval |
|---|---:|---:|
| Development uploaders | −0.017 | −0.094 to +0.061 |
| Other uploaders | −0.016 | −0.092 to +0.063 |
| Combined | −0.016 | −0.070 to +0.036 |
| Corvid audio evidence at all three pulses | −0.011 | −0.068 to +0.044 |
| Also low acoustic crowd score | −0.043 | −0.110 to +0.019 |
| Corvid audio and agreement with narrower visual tracks | −0.012 | −0.072 to +0.046 |

## Why the within-clip result deserves caution

66 clips had both conditions. Average the difference within each clip
and then per uploader. Resample uploaders 5,000 times. For manual
checks pick the closest disjoint pair of moments per clip, breaking
ties with the smaller difference in mean peak level.

| Within-clip comparison | Clips | Uploaders | Difference | 95% interval |
|---|---:|---:|---:|---:|
| All eligible windows | 66 | 61 | +0.117 | +0.018 to +0.219 |
| Closest pair | 66 | 61 | +0.136 | +0.014 to +0.264 |
| Pair with visible change and stable framing | 20 | 19 | +0.106 | −0.015 to +0.234 |
| Also repeated call-like sounds in both | 12 | 11 | +0.009 | −0.106 to +0.123 |

The assistant reviewed three muted frames per moment without scores.
[Visual codes](review.json) follow hashed clip order. Signs indicate a
gain or loss in chronological order. Magnitude 1 denotes clear change
with stable framing (20), 2 a change with framing concerns (14), 3
apparently unchanged (17), and 0 uncertain (15). Even the 17 clips with
no apparent change in the selected frames gave +0.262 across all their
eligible windows. A change in the tracking output can reflect visibility
or camera motion. A frame review of one pair cannot validate a whole clip.

For the 20 clear changes, inspect 40 shuffled spectrograms with marked
onsets and no displayed bird counts. [Acoustic codes](audio_review.json)
list the 28 one-based panels showing plausible repeated call-like sounds
at all three marks. Twelve clips passed on both sides. Six of their 11
uploaders showed a positive difference. This is a subjective follow-up
after seeing aggregate results. It can filter out genuine variation.
There was one analyst and no independent validation of species, caller
or continuity. A visible bird may be silent. All intervals are exploratory.

**What changed.** Use visual counts to find candidate clips. Require
independent evidence that the same individual produced all three sounds
before interpreting a change as vocal adjustment.
