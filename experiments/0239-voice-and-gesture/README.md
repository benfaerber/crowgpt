# 0239 · Does a begging score rise during a visible display?

**The older score rises. The new within-juvenile score fails.**
The largest, most reliable change is a rise in sound level.
[Visual marks](../0238-silent-solicitation/README.md) ·
[Plan written before detailed marking](PLAN.md) · [Results](results.json)

## Within the same scene

There are 22 paired clips from 19 uploader groups. Each has one
or more intervals with a directed display and comparison intervals
where the apparent focal bird stays in view. Give every uploader
equal weight. Average scores within condition, subtract within
clip, then average clips within uploader. For the rank, compare all
eligible display patches to comparison patches in the same clip
with half credit for ties, then average in the same order.

| Score | Groups higher | Mean difference | Mean rank | Bootstrap 95% interval for rank |
|---|---:|---:|---:|---:|
| 0110 archive | 16/19 | +3.74 | .717 | .647–.781 |
| 0237 juvenile | 3/19 | −7.60 | .382 | .291–.477 |
| 0237 trained on quieter excerpts | 15/19 | +1.48 | .665 | .592–.739 |
| 500–4,500 Hz level | 18/19 | +10.15 dB | .814 | .750–.871 |

The two planned one-sided sign-flip tests use the mean differences
and all 524,288 sign patterns. Holm-adjusted p is .000053 for 0110
and .9995 for 0237. Unadjusted sign tests give .0022 and .9996.
Flipping signs assumes symmetry under the null. The intervals
resample uploader groups 20,000 times. Model outputs are scores
on different scales. Their magnitudes are not comparable.

The soundtrack is decoded from its beginning at 48 kHz. Take the
0237 tapered, normalized 450 ms segment every 100 ms and use only
patches wholly inside one mark. The two conditions have 1,736 and
1,437 overlapping patches. Neither count is an effective sample
size. The 0110 model was originally fit to whole recordings. Here
both models see repeated copies of an isolated sound. No offset is
optimized. One clip is missing 11.84 s at the end of its audio and
another has a start discrepancy over 100 ms. Both contribute where
there is actual coverage. A constant soundtrack outside D was dropped.

## Checks on the association

| Subset | Groups | 0110 rank | 0237 rank | Level rank |
|---|---:|---:|---:|---:|
| Both birds visible | 17 | .717 | .389 | .832 |
| Bill contact somewhere | 15 | .694 | .376 | .820 |
| Extra 250 ms buffer | 16 | .701 | .394 | .812 |
| Audio quality check | 16 | .711 | .356 | .830 |
| No earlier sheets | 11 | .651 | .420 | .806 |
| Ambiguous P instead of D | 18 | .678 | .394 | .699 |
| Matched within 1 dB | 17 | .545 | .418 | .563 |

Match all cross-condition pairs within 1 dB, requiring at least
four distinct patches each way. For 0110 the matched rank interval
is .473–.627. Only seven of 17 uploader means are higher. Equal
absolute levels do not guarantee equal signal-to-noise ratios.
The audio quality check requires duration agreement within 250 ms,
start agreement within 100 ms, a 90th percentile level above −65 dB
and a range of at least 6 dB. Other edits can remain.

Use circular rotations of the local score tracks including up to
five seconds of flanking audio. The observed 0110 contrast exceeds
all 20,000 random alignments. It peaks near −0.2 s on the displayed
grid, as does level. That difference is within the timing uncertainty
of the visual sampling. Circular shifts are a diagnostic because
the ends of a scene need not be exchangeable. Across videos, ranking
mean active D against mean C gives .865 for 0110 and .146 for 0237.
Different cameras and scenes weaken this comparison.

**What changed.** Reject 0237 as a general detector and investigate
its feature scaling in [0242](../0242-sound-beyond-level/README.md).
Keep 0110 as a comparison. The result supports co-occurring activity.
A specific caller, food transfer, or message to another bird requires
other evidence.
