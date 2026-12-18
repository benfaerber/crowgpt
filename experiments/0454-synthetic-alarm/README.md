# 0454 · The alarm classifier and the listener can disagree

**Peak frequency and slope put all 32 natural territory
averages in the right call category.** But when experimenters
made a mobbing call flat, raised the peak to match an aerial
call and removed its introductory hook, only six of 16 wild
superb fairy-wrens reacted fearfully. A synthetic aerial call
got that response from **14 of the same 16**. Eight changed
their response. All eight changed in the same direction.

The behavioral contrast was already reported by the authors.
The predictive checks below use the same study and its
proposed cues. [Plan](PLAN.md) · [All scores](results.json)
· [Prediction code](alarm_scores.py)

## What information survives dropping the obvious features?

Pairs of note types from the same territory are rare. We have
32 natural aerial alarm elements from 16 territories and 48
mobbing elements from another 16 with seven territories in
common. Take measurements of mobbing notes *after* the hook,
and full aerial elements. Leave out each territory across
all types, standardize the training measurements and fit
logistic regression with C=1. Equal weight per class, then
territory within class, then element. At test, classify each
element at .5 or average probabilities for the elements of
one call type in that territory before classifying.

| Features | Balanced accuracy per element | Right averages / 32 | Pairs in order / 7 |
|---|---:|---:|---:|
| **Four proposed base features** | **91.7%** | **29** | **6** |
| Bandwidth | 93.2% | 30 | 7 |
| Frequency irregularity | 86.5% | 30 | 7 |
| Entropy | 93.2% | 29 | 6 |
| Power uniformity | 91.7% | 30 | 6 |
| Peak and slope | 96.9% | 32 | 7 |
| Duration | 75.0% | 24 | 7 |
| Modulation rate | 59.4% | 19 | 6 |

The four features clear the 80% target. They can covary with
the omitted cues. Removing measurements from a classifier
does not make those properties equal between the sounds.

With the hook included, the four features got 31/32 averages
and frequency irregularity alone 32/32. One full mobbing
element has bandwidth 187.5 Hz greater than high minus low.
Recomputing width leaves the four-feature result unchanged.

The comparison of natural and synthesized endpoints covers
16 examples per class, matched to element and territory. The
duration column is repeated identically. Both bandwidth and
frequency irregularity are available. Training on full natural
elements from the other territories, these two together
classified all 32 synthetic endpoints correctly. Using the
hook-excluded training measurements gave 31/32. Only this
second classifier's *training* had the hook removed. There
are no measurements of the intermediate playbacks in that
table, and no key from each playback exemplar to its listener.

## What can we predict on a new treatment?

The 240 trials include 32 natural examples, 16 control calls
and 192 synthetic alarms. Use the synthetic alarms alone.
The original authors found effects of the base element and
hook. Here the test is **all 96 trials of the six intermediate
versions**. For each trial exclude its territory across all
experiments, plus the entire version being tested, from
training. Check that the focal bird is absent from training.
Fit logistic regression (C=1) to binary design flags.
Fearful includes freezing and startling as well as fleeing.
Scanning and no response are the alternatives.

| Predictors | Mean squared probability error ↓ | Balanced accuracy |
|---|---:|---:|
| Base, hook, slope and peak | .237 | 57.9% |
| Hook, slope and peak | .302 | 58.9% |
| Base and hook | .229 | 59.3% |
| Base alone | .243 | 59.3% |
| Prevalence in training | .268 | 50.0% |

The four flags pass the planned comparisons in squared
error. The improvement over base alone is small and using
only base and hook does better. Weighting training treatments
equally gives .235 for all four versus .228 for base and
hook. Keeping training examples of the same treatment on
other territories gives .240 versus .234. Each version was
tested in only one experiment.

| Intermediate version | Fearful / 16 | Four flags | Three edits | Base and hook |
|---|---:|---:|---:|---:|
| Mobbing, flat | 3 | .219 | .426 | .165 |
| Mobbing, no hook | 6 | .344 | .202 | .440 |
| Aerial, hook added | 11 | .746 | .518 | .711 |
| Mobbing, flat and no hook | 8 | .440 | .581 | .410 |
| Mobbing, raised peak and no hook | 6 | .403 | .713 | .444 |
| Mobbing with all three edits | 6 | .635 | .863 | .444 |

The base flag describes the stimulus recipe. A model that
gets this information has a substantial advantage over a
listener who gets only the sound.

## Change just one flag

In experiment four, everyone heard all four treatments.
Relative to the fully edited mobbing call, restoring a slope
changed three responses towards fear and three away. Lowering
the peak changed two towards fear and none away. Switching to
the aerial base changed eight towards fear and none away. This
comparison of changes is a follow-up. The physical sounds
could differ on many other dimensions.

Aerial came earlier for nine birds and later for seven. Five
of eight changes favoring aerial came with it earlier.
The one-sided sign reference gives 1/256, corresponding to
the study's two-sided .008. A deterministic rule given only
the three identical flags can at best get 20 of these 32
responses right. Even with the bird's identity and the best
fixed prediction for each bird, that ceiling is 24/32. This
says nothing about what a more detailed sound model could do.

Case folding merged two spellings of a territory, yielding
22 territories and 41 distinct listeners. Each experiment has 16
territories, half with a male focal bird. Listeners changed
within five and four territories in the first two experiments,
none in the last two. Alarm orders are a permutation within
each territory. Including the control duplicates an order in
12 of 16 blocks of the first experiment. No model uses order.

Run `python run.py` in the representation environment with
the local workbooks.

**What changed.** Evaluate models of alarm recognition on
manipulations as well as natural calls. For a test separating
these explanations, retain the measured features of each
intermediate stimulus and its listener's response together.
