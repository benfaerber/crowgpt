# 0357 · Finding short exchanges worth checking

**166 of 291 flagged pairs had both names right**, recovering 13.0%
of the 1,273 known changes. This meets the development target for
finding examples to review. The screen missed every documented mate
change in B.

[Plan](PLAN.md) · [Scores and errors](results.json) ·
[Underlying detector](../0356-continuous-rooks/README.md)

A success requires two one-to-one matches to named calls, both starts
within 100 ms of the corresponding labels, interval overlap at least
25% of the union, both names correct and the annotated starts within
one second of one another. Same-bird repeats, uncertain material and
unreviewed stretches all count against precision.

## What happened on 23.25 hours?

| Keep rule | Selected | Both right | Precision | Recall | Mate hits / nominated |
|---|---:|---:|---:|---:|---:|
| Every different guess | 5,693 | 460 | 8.1% | 36.1% | 124/495 |
| Change score ≥ .5 | 1,596 | 271 | 17.0% | 21.3% | 54/202 |
| Confidence product ≥ .5 | 200 | 94 | 47.0% | 7.4% | 11/24 |
| Product, best tenth per date | 577 | 183 | 31.7% | 14.4% | 26/75 |
| Learned, best tenth per date | 577 | 253 | 43.8% | 19.9% | 63/116 |
| **Learned ≥ .5** | **291** | **166** | **57.0%** | **13.0%** | **38/63** |
| Learned ≥ .8 | 2 | 2 | 100% | 0.2% | 1/1 |

Average precision was .496 versus .343 for the product of two detector
peaks, two voice confidences and the probability of a change. On the
primary rule the 95% resampled date intervals were 51.5–71.9% for
precision and 8.3–19.3% for recall. Mates had 60.3% precision and
10.1% recall (38 of 375). Resample whole dates 20,000 times within
each colony. The 18 dates cover only 22 individuals, with repeated
calls and reused pairs. They give no uncertainty estimate for a new flock.

| Primary | A | B |
|---|---:|---:|
| Right / selected | 144/259 | 22/32 |
| Recovered / all reference changes | 144/1,065 | 22/208 |
| Mate hits / nominations / reference | 38/59/333 | 0/4/42 |
| Dates with a success / all | 9/10 | 7/8 |
| Files with a success | 11 | 8 |

One A date accounted for 124 nominations and 60 hits. Dropping it
leaves 106/167. No single recording accounts for the result.

## Where it failed

* Two detections within the time limit were available for 715 of the
  1,273 changes. The rest were already lost before naming.
* Of those 715, the two guesses were different on 686 and both names
  were right on 460. The screen kept 166 of the 460.
* Of 125 accepted errors, 13 were real changes with wrong names, eight
  were repeats, and 104 missed at least one required mark. Of the
  latter, 47 touched groups, 31 were in unreviewed time, 20 touched
  songs, five overlapped or duplicated calls and one touched an
  unnamed call.

## Reproduce

Use 0356's saved posteriors, intervals and predictions. For every
candidate blend voice probabilities two parts broad enrolment to one
part stricter isolation. This changes the baseline from 0356. The
additional model sees only the evidence for detection, voice certainty
and change, including call widths and gaps. No bird name, social label,
calendar feature or audio identifier enters the scoring model.

Leave out a whole date for the final booster fit. The underlying models
used different folds so a base model for one training example can have
seen the test date. This is a development estimate. Separate recordings
are reserved for the frozen rule in 0358.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0357-audio-confidence
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** The listener can collect some good two-voice examples
without hand marking. It is too selective to use the output as a census of
partnerships. Keep the misses and shortlisted errors visible.
