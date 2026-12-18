# 0411 · The same test on two vibration sensors

**Both directions passed in a different recording setup.** This
is one co-housed zebra finch pair over 3.09 hours on a single date.
The readout works on starts identified by separate body sensors
with human correction, without the channel detector used in 0396.

[Plan](PLAN.md) · [Measurements](results.json) · [Rule](../0410-time-to-evidence/README.md)

## After at least two seconds without a start

| Bird responding | Replies / matched starts | Actual | Nearby baseline | Excess | Block lower limit |
|---|---:|---:|---:|---:|---:|
| Male | 149 / 750 | 19.87% | 7.15% | +12.72 pp | +8.20 pp |
| Female | 101 / 278 | 36.33% | 11.53% | +24.80 pp | +18.62 pp |

The first following start of the responding bird must be
100–800 ms after the opener. Compare against nearby control times
with the same quiet rule and a similar time since that bird last
started. A flag requires enough data and a positive lower bound
under the five-minute block check in 0410.

| File | Male excess | Female excess | Flags |
|---|---:|---:|---|
| 87 | +17.71 pp | +23.50 pp | Both |
| 89 | +6.37 pp | +26.92 pp | Both |
| 93 | +8.23 pp | +24.74 pp | Too few blocks for either |

The 6,524 starts come from all three densely annotated files.
Headers confirm 24,000 samples/s. Use observed starts for the
analysis boundaries, keeping files separate. No sound or sex
label enters the score. Two independent sources of timestamps
reduce the risk that the effect requires crosstalk on paired
microphones. The birds still shared a cage and could have been
reacting to events we cannot see.

## Disrupt the match

* Rotate the female files by one place or two. The four directional
  excesses run from −0.81 to +0.65 points, with no flags. Both
  correct alignments cropped to the same lengths pass both ways.
* Shift one stream in either direction by 5, 10, 20, 40 or 80
  seconds. None of the 20 directional checks passes.
* Drop all 417 starts with the other bird within 50 ms and
  recompute everything. Excesses are +11.24 and +25.15 points.
  Collapsing rapid same-bird runs instead gives +12.74 and +24.80.
  Both directions pass each check.

The perturbations all reuse one pair. None is a separate trial.
The positive result bears on the recording method. It cannot
establish why either bird called, a difference between sexes, or
how routinely new pairs would show this.

## Reproduce

Run `run.py` with the 0410 environment and the annotation tables
in the [local note](../../data/research/outside-paired-sensors/ORIGIN.md).
The loader verifies file hashes, sample counts and interval bounds.
Tests cover clock conversion, both cleaning rules and matching
unequal spans across files.

**What changed.** Keep separately identified vibration starts as a
positive check on two-way timing. Retain the insufficient-evidence
outcome even for a file in which both point estimates look large.
