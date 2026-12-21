# 0197 · What happens to an acoustic stream when another enters?

**American Crow showed a lower rate of continuation in both splits, with
wide uncertainty. The direction varied across the other corvids.**
The detector is vulnerable to masking, measured directly in
[0200](../0200-the-same-caw-twice/README.md) and
[0210](../0210-another-chance/README.md).

| Contributor split | Eligible / matched | Files / people | Entry | No entry yet | Difference in points, 95% interval |
|---|---:|---:|---:|---:|---:|
| American Crow development | 115 / 72 | 34 / 22 | 63.0% | 69.3% | −6.3 [−18.9, +4.7] |
| American Crow check | 42 / 28 | 16 / 13 | 64.3% | 79.5% | −15.2 [−42.5, +10.2] |
| Other six species development | 225 / 101 | 59 / 32 | 55.8% | 55.9% | −0.1 [−16.8, +16.0] |
| Other six species check | 274 / 101 | 70 / 30 | 61.3% | 49.5% | +11.8 [−5.6, +29.9] |

0151 found recurring direction signatures in 324 American Crow files.
The same procedure yielded 1,353 additional recordings. A and B refer to
acoustic positions. An echo, a changing location or a different animal
can be assigned to one. Blackouts are especially plausible when two
sounds overlap. Splits follow the 0138 normalized recordist hash.

Repeat the last A interval as a forecast, allowing B only after 100 ms
and at least 100 ms before the forecast. Restrict both entry and control
to the same A position in a file, ordinal (four or more pooled), pace
within 150 ms, and level within 6 dB. Match on how long A has gone
without another call, comparing no B **yet** at that instant. A
continuation is an A start within 1.2 seconds of the last pre-entry A.
Average alternatives per case, cases per file, files per contributor.
The intervals resample contributors with 5,000 sets of exponential weights.

[Displacing](shifts.json) B by 3 seconds or more inside a file and
reselecting matches produced continuation contrasts at least as negative
in 19.8%, 7.0%, 41.0% and 89.4% of the respective comparisons including
the observed one. This moves detections through time without recreating
the sound of a collision. [Plan and sensitivities](PLAN.md).

Use the BirdNET Python environment at the project root, after 0138 and
0151. Run `catalog.py` to cache the other species, then `run.py` once
each with argument `main0`, `main1`, `other0`, `other1`, followed by
`placebo.py`. Aggregate JSON files have the corresponding names.

**What changed.** Do not infer that birds give way from a drop in
detections. Among runs continuing on both sides of the comparison,
starts tended to be late in all four samples. Check the timing itself
and test for missed calls by replaying unchanged audio.
