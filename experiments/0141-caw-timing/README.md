# 0141 · Timing changes within and between caw sequences

**The strongest repeatable result is slowing.** Among 2,773 sequences
of four or more acoustic events in American Crow recordings, the last
onset interval exceeded the previous one 68.0% of the time, splitting
ties and giving equal weight to 519 recordists (95% interval 64.9–71.1%).
The corresponding mean increase was 20 ms. See 0145 for the trajectory.

[Plan](PLAN.md) · [Results](results.json) · [Sensitivity](audit.json) · [Reproduction](../0146-field-check/FINDINGS.md)

Use the 0138 algorithm, lowering minimum length to two. The American test
half contains 5,261 eligible sequences in 1,952 recordings from 700 recordists.
The 0138 endpoint analysis had already used these recordings. The following
timing outcomes were fixed separately. Use the same recordist aggregation,
sign randomization and bootstrap as 0138. Holm covers these four questions.

| Test | Recordists | Estimate (95% interval) | Adjusted p |
|---|---:|---:|---:|
| First width within 6 dB of peak, two calls minus longer | 211 | +32 ms (20–45) | .0002 |
| First onset interval, two calls minus longer | 211 | +83 ms (61–104) | .0002 |
| Shuffled minus observed onset interval variance | 409 | +1,292 ms² (756–1,818) | .0002 |
| Last interval minus preceding interval | 519 | +20 ms (8–32) | .0006 |

Compare differently sized runs **in the same file** (2,661 pairs). With
three versus longer, the first interval difference is +50 ms (28–72).
The width estimate varied considerably across development, test and
recovered audio. Duration and gap errors share a boundary, so the variance
effect alone cannot establish active rhythm compensation. The shuffle
expectation for variance is the sum of the within-run population variances
of durations and gaps, under a uniform random reassignment of gaps.
Length-dependent detection and different callers remain possible.

## Checks

The second decoder processed 6,308 M4As, two other files and 1,281 usable
video soundtracks. After duration and exact-duplicate checks, 4,764 audio
and 1,232 video files remained. For untrained timing contrasts both halves
enter. Only held-out names enter the learned archive comparison. Media
do not guarantee independent recordists or birds.

| Additional cohort | Sequences | Recordists or uploaders | Last interval longer | First interval excess for two-call runs |
|---|---:|---:|---:|---:|
| Recovered American Crow | 313 | 166 | 68.0% | 77 ms (38 recordists) |
| Video audio, mixed corvids | 259 | 144 | 69.5% | 91 ms (52 uploaders) |

Relaxing or tightening the gate by 6 dB gave 68.9% and 69.4% among
recordings with at least one eligible original run. Varying the gap
definition from 600 to 1,100 ms gave 69.3% and 68.1%. Requiring no
additional faint event within a second, regular pacing, similar spectra
and final levels within 1 dB gave 75.5% on 782 sequences. Using each
event's own half-amplitude rising edge there gave 74.4%. The final event
being louder still gave 65.7% on 1,196 sequences in that separate check.

The 0138 classifier itself scored 58.1% on 292 recovered American Crow
pairs and 52.2% on 413 video pairs. The pacing evidence transfers more
consistently than the learned sound comparison.

## What changed

Model cadence as a trajectory. Test prospective utility separately in
0143 and assess the shape in 0145. Do not infer an intended count.
