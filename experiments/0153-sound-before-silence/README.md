# 0153 · Does a caw sound different before a sequence ends?

**We could not reliably identify an approaching end from a change in
tone beyond timing, loudness and duration.** A whole sequence can carry
information about length even if its last few notes have no distinctive
ending sound. We have not measured what a crow perceives.

[Listen to matched examples](http://127.0.0.1:8153/) · [Plan and amendments](PLAN.md) · [Main results](results.json) · [Matched checks](checks.json) · [Tree models](trees.json) · [Pulse detector](../0154-hearing-a-pause/README.md) · [The named pair](../0155-familiar-voices/README.md)

## Two ways to hear the end

Take a caw at position k, from 3 to 6. In the first test, ask whether
it is the last. In the second, keep only sequences with at least one
more caw. Ask whether exactly one remains. The second test never gets
to hear the final caw of either group. It conditions on continuation and
does not predict whether the next caw will happen.

Use 0147's 3,275 development and 4,253 test American Crow sequences with
at least three detected events, on disjoint normalized recordist names.
The same sequence can contribute several decisions. A sequence ends in
at least 1.2 s below the 0138 event gate. Segmentation, eligibility and
the one-caw-ahead restriction use future information. The predictors
never receive future gaps or events. See [0154](../0154-hearing-a-pause/README.md)
for a test with earlier selection. The archive has been studied before.

## What the sound adds

| Decision | Test decisions | Timing AUC | With envelope | With spectrum too | Added spectral bits, 95% interval | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| Final now, first 120 ms | 9,780 | .649 | .652 | .633 | −.0135 (−.0264 to −.0007) | .133 |
| Final now, whole note | 9,780 | .649 | .666 | .653 | −.0089 (−.0201 to .0023) | .354 |
| One left, first 120 ms | 6,207 | .596 | .609 | .629 | +.0048 (−.0022 to .0121) | .384 |
| One left, whole note | 6,207 | .596 | .613 | .631 | +.0043 (−.0035 to .0121) | .384 |

AUC measures ranking. The primary statistic is improvement in log loss
in bits per decision, which also penalizes overconfident probabilities.
Positive means better. For the whole-note one-left test, everything
together improved on timing by .0114 bits (.0031–.0197). Adding the
latest spectrum to a model already using earlier spectra and current
loudness and duration yielded −.0014 bits (−.0098 to .0074). The
corresponding gain in the 120 ms test was −.0016 (−.0091 to .0062).
The broader association does not isolate a change in the current caw.

## A comparison within the very same recording

In this follow-up, match two sequences at the same ordinal and require
**every** corresponding onset interval heard so far to agree within
50 ms. Which one ends sooner? Average wins with half credit for ties
within file and position, then within recordist, then equally over
recordists. The pairs can share calls. These estimates use whole caws.

| Question | Pairs | Recordists | All features, 95% interval | Lift over envelope, percentage points |
|---|---:|---:|---:|---:|
| Ending now | 1,130 | 146 | 54.1% (47.7–60.5) | +4.1 (−2.2 to +10.8) |
| One left | 751 | 116 | 50.8% (43.8–57.9) | −0.8 (−9.1 to +7.6) |

The local player illustrates ten matched pairs at position three. Each
uses a different Xeno-canto recordist. We take the first eligible examples
in hash order within the cleaner subset, with no selection on model wins.
The same recording can include different birds. The traces show waveform
peak magnitudes on a square-root scale. The examples are labelled for
inspection and collect no grades.

## Method and sensitivity

* Use the last three caws. The baseline sees count, elapsed time,
  opening, average and latest intervals and measures of slowing. Add
  received energy, its time course and, for whole caws, duration. Compare
  adding spectral center and spread, entropy, periodicity and lag,
  frequency bands, cepstral shape and changes within and across calls.
  Lag is a periodicity proxy. We did not identify a unique fundamental.
  Use 25 ms windows every 10 ms at 16 kHz in the 500–4,500 Hz band.
  All fixed windows start at the segmented onset, including prior notes.
* For each design tune logistic C over .003, .03, .3 and 3 by three
  development folds grouped by recordist. Standardize on training folds
  and clip at five standard deviations. Each recordist has total weight
  one. Use 5,000 recordist bootstraps for marginal intervals and 20,000
  two-sided sign flips under symmetry with Holm over the four primary
  contrasts. There are 632 test recordists for now and 519 for one left.
* An exploratory shallow boosted tree gained .0103 bits (.0013–.0191)
  for ending now in 120 ms. Against a baseline already using past
  spectra, this fell to .0021 (−.0036 to .0079). A similar gain did
  not recur on the broader 0154 pulse task. See the linked results for
  other recordings, video and cleaner subsets. These checks are
  unadjusted and several share the same source recordings.
* File hash checks against the existing decoded audio passed for the
  archive and supplementary files. Some decodes logged MPEG warnings.
  Automated events can include unrelated sounds, caller changes and
  several calls merged into one.

## Reproduce all three analyses

Use the existing 0138, 0139, 0141, 0143, 0147 and 0150 data and scripts.
From the project root, run the following commands. The report is a single
offline HTML file under the ignored data directory. It embeds all audio.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0153-sound-before-silence
e=experiments/0154-hearing-a-pause
f=experiments/0155-familiar-voices
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$py" "$d/measure.py" strict
"$py" "$d/measure.py" pulse
"$py" "$d/run.py"
"$py" "$d/checks.py"
"$py" "$d/trees.py"
"$py" "$e/run.py"
"$py" "$e/envelopes.py"
"$py" "$e/novelty.py"
"$py" "$f/run.py"
"$py" "$d/report.py"
python3 -m http.server 8153 --bind 127.0.0.1 --directory "data/$d/report"
```

**What changed.** Keep rhythm as the reference for predicting the next
beat. Do not use the latest spectrum as a reliable signal that the
partner can start calling. The remaining uncertainty allows small
effects and cues outside these measurements.
