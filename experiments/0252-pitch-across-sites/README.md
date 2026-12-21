# 0252 · Do later begging sounds rise in pitch across recordists?

**No reliable rise.** In 68 contributing groups the average fraction
of later sounds that were higher was .494 (95% interval .459–.531,
one-sided sign flips p = .617). The same procedure gave .496 in the
comparison group. Within individual sounds, pitch often fell in both
sets. The across-call prediction failed.

[Plan](PLAN.md) · [Frozen rules](LOCK.md) · [Results](results.json)
· [Marked juveniles](../0251-pitch-in-marked-crows/README.md)

## From recording to comparison

Start with 1,176 recordings from 614 contributors. Cap at 600 s
per recording, affecting four files, and remove one repeated decode.
The analysis covered 26.59 hours. Among 183 recordings in the
target category, 97 have a positive review, covering 191 reviewed
seconds, and 86 have a relevant term in the notes. The remaining
992 have another reviewed crow sound. A description can be wrong
and does not identify every burst in a recording.

Detect bursts as in 0246 without a microphone-specific upper bound.
Score with 0242 trained on contributors in other folds. Require
five measurable bursts and gaps up to 750 ms per run. Average the
fraction of later-higher pairs, ties half, over runs in each 30 s
cluster, then clusters in a recording, recordings per person and
people equally. Clusters within a recording can share birds. The
target has 230 runs in 99 clusters with 2,258 pitch measurements
in 2,555 bursts. The hypothesized direction won in 30 of 68 groups.

| Eligible group | Recordings | Contributors | Later higher | 95% interval |
|---|---:|---:|---:|---:|
| Combined primary | 89 | 68 | .494 | .459–.531 |
| Positive review | 41 | 36 | .484 | .447–.523 |
| Additional mention | 48 | 40 | .503 | .451–.556 |
| Comparison | 109 | 90 | .496 | .464–.528 |

People can occur in multiple rows. Requiring overlap with a positive
reviewed second gave .514 on 24 contributors. With three instead
of five bursts the combined estimate was .477. Removing the learned
sound filter gave .480 and increasing the maximum gap to 1.5 s
gave .471. The mean pitch shift between halves of runs was
+.56 Hz (−4.32 to +5.56). Within individual bursts the estimated
change was −12.8 Hz (−16.0 to −9.2) in the combined group and
−8.3 Hz (−13.8 to −2.5) in the comparison. Missing estimates and
harmonic ambiguities limit interpretation of this secondary measure.

Run `extract.py` after 0242, 0246 and 0251, then `run.py`.
The cache resumes per recording. The target result was inspected
after the target recordings were processed, with rules frozen and
the comparison extraction still running. The completed run gave
the same target estimate.

**What changed.** Retire the later-higher rule as general evidence
of begging. Keep within-call pitch movement available as a comparison
measure for other work.
