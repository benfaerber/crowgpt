# 0138 · Can the sound of a caw identify the end of a sequence?

**Yes, weakly, in selected American Crow recordings.** This concerns a
local pause of at least 1.2 seconds. The 15-second cessation question in
0119 is separate. See [the research summary](../0146-field-check/FINDINGS.md)
for the follow-ups and reproduction order.

## Data and method

[Plan](PLAN.md) · [Results](results.json) · 2026-12-15

A file needed the archive species tag and a corresponding BirdNET detection
at confidence 0.5 or above. Of 30,440 candidates from seven species, 6,398
failed the initial decoder, 6,072 failed the 7–300 second duration cut and
153 had identical decoded audio. That left 17,817, including 9,146 American
Crow files. 0141 recovers most unsupported formats separately. File and
model selection can bias the distribution of sounds.

Hash normalized recordist names, keeping every date for a name on one side.
This blocks exact name matches, with residual risk from aliases, birds
recorded by multiple people and differently encoded copies. The split is new
to this analysis. Other experiments have used parts of this archive.

The scanner measures 500–4,500 Hz energy every 10 ms. The gate is the
higher of 8 dB above the 15th percentile and 19 dB below the 99.5th.
Merge breaks under 80 ms and group events with gaps under 850 ms.
Require live flanks of at least 1.2 s, events 140–800 ms, onset separation
at least 230 ms, SNR proxy at least 14 dB and level range at most 13 dB.
Each peak must be in a target-positive detection interval. These are
automatically segmented acoustic events. Multiple callers and unrelated
sounds remain possible.

Train a class-symmetric linear logistic comparison on final minus preceding
features, with equal weight per recordist. Only American Crow development
data enter training (3,275 sequences from 616 recordists). The full model
uses level, widths, envelope and spectral features. The short version
uses a fixed 122 ms patch around a loud part, including relative dynamics.
Neither gets timestamps or gaps. Whole-file thresholds and complete sequence
selection make this a retrospective test. See 0143 for prefix prediction.

## American Crow tests

| Comparison | Observations | Recordists | Estimate and 95% interval | Holm p |
|---|---:|---:|---:|---:|
| Final vs preceding | 4,253 | 632 | 57.9% (55.0–60.7) | .0002 |
| Short patch | 4,253 | 632 | 55.3% (52.2–58.1) | .0018 |
| Equal ordinal in different runs from one recording | 5,734 | 302 | 56.0% (52.0–60.1) | .0059 |
| Excess same-length neighbors over random order | 329 files | 156 | −0.21 pp (−2.14 to 1.81) | .831 |

Average comparisons within recordist, split ties, resample recordists
5,000 times, and randomize the signs of centered recordist effects 20,000
times. Randomization assumes symmetry. The repeat test preserves the
length histogram per file. Its observed rate was 34.3% against 34.5%
expected. Four tests share the Holm adjustment. Subgroups are diagnostic.

The last event averaged 0.28 dB quieter and 8.6 ms shorter. In windows
passing 0109's low-crowd cut with detectable American Crow and no strong
other species, the main comparison scored 57.6% over 316 recordists.
The equal-ordinal short-patch test fell to 51.5% (47.5–55.5). Level,
range, call duration and movement remain explanations. Transfer to
Common Raven was near chance (52.2%). The largest transfer species
therefore gives little support for a universal acoustic ending signal.

## What changed

Keep acoustic ending scores as weak comparison features. Use the better
replicated pacing effect in 0141 for scientific interpretation. Defer any
automatic end-of-turn or meaning label.
