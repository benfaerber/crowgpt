# 0446 · A clue in the first 75 milliseconds of a jackdaw call

**73.2%** for a two-way choice, hearing only the first 75 ms of
a query clip and one reference from each of two male jackdaws.
The two references had original durations within 5 ms of each
other. Duration alone gave **54.4%** on exactly these choices.
The [0445](../0445-follow-the-voice/) comparison was fitted to
rooks. A simple untrained comparison of the same features gave
**71.6%**.

[Plan](PLAN.md) · [Scores and coverage](results.json) ·
[Recording and annotation checks](../0430-contact-across-recordings/)

## A small test with many combinations

T5 has 145 harmonic clips of the six birds with calls also in
T6. Take all pairs of T5 clips meeting the length requirement
and representing different birds. For each of those birds,
use every one of its T6 clips as a query. No limit on query
length. Take the 75 ms from the start of each supplied clip.
Average over file combinations, then available rivals, then
birds. There are 764 reference pairs, **12 of 15** possible
pairs of birds and 27,979 choices made from just 125 queries.
Five birds beat 50%. The six scores in the order used in 0430
were 78.7%, 97.2%, 41.0%, 79.0%, 54.0% and 89.4%.

Reassign entire T6 bundles to T5 identities. Hold fixed the
comparisons between T5 references. Two of 720 assignments
reached or exceeded the observed performance. This is a test
of correspondence conditional on exchangeability. T codes
identify recording groups. We have no evidence they are
separate days. This follows other tests on the same birds.

| Length tolerance | Reference pairs | Bird pairs | First 75 ms | Last 75 ms | Whole call |
|---|---:|---:|---:|---:|---:|
| 1 ms | 161 | 12 | 76.0% | 68.1% | 66.3% |
| 2 ms | 314 | 12 | 74.3% | 67.0% | 66.9% |
| 5 ms | 764 | 12 | 73.2% | 66.5% | 66.1% |
| 10 ms | 1,444 | 14 | 72.9% | 66.0% | 66.1% |
| 20 ms | 2,698 | 14 | 72.2% | 67.2% | 66.0% |
| Any | 7,886 | 15 | 72.9% | 66.9% | 67.9% |

With a 5 ms tolerance, level alone gave 58.1%, energy patterns
below 250 Hz gave 49.6%, and requiring the reference form labels
to match as well gave 71.2% for the first 75 ms. Reversing the
two groups gave 71.6%. Training clips and query clips may still
differ in background, orientation, trimming and pace. The
beginning of a supplied clip need not be the very beginning
of the vocalization. This result concerns the comparison
of clips by a machine.

When the calls also change from harmonic to noisy, a much
smaller comparison with reference groups T6 and T7 gave
66.5%, with 3/24 assignments at least that high. Only four
birds were eligible and just one query came from one bird.

Run `python run.py` with the local 0430 features and 0445
weights. The unrestricted whole-call score must reproduce
0445 exactly to numerical precision.

**What changed.** Run a separate opening test in wild rooks.
Retain both whole-call and fixed excerpts when length alone
identifies individuals.
