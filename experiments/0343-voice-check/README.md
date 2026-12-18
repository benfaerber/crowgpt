# 0343 · Recover both caller identities from sound on other days

**Some social information survives the loss of test-day names.**
A voice model gave **74.3%** on [0340's comparison](../0340-social-timing/README.md)
against a same-sex alternative. The corresponding score with the
observer's identities on just these clips was 89.0%. The voice model
put a documented mate first among everyone for only 6 of 16 paired
birds. It frequently mistook a repeat for a second caller.

[Plan](PLAN.md) · [Counts and results](results.json)

## What the model could hear

Use only the 24 available recordings in the two primary years, 18
dates. Keep the annotated boundaries and all named, non-song calls
of 80–2,000 ms at least 50 ms from every other label and the file
edges. This leaves 6,816 unique waveforms. For each date, train on
the **other** dates in that colony, only using examples separated
from everything by at least one second. This makes it hard to learn
two nearby birds as an answering pair. Some of the training examples
could still have been identified by ear.

Choose the strongest channel in the 300 Hz to 10 kHz band for each
call. Combine a level-normalized BirdNET embedding with relative
spectral levels in 96 bands summarized over the call and thirds.
Standardize each feature on the training calls, clip at five standard
deviations and divide each block by the square root of its width.
Multinomial logistic regression uses C = 10 and weights proportional
to the inverse square root of class count. No social labels enter the
fit. Score the timing of the most likely identities, including any
spurious links they create, over all dates. Thus a voice has to be
learned on a different day, but the summary is still retrospective.

| Inputs to caller identification | A rank | B rank | Pooled rank | First among all |
|---|---:|---:|---:|---:|
| Original labels on the eligible subset | 88.0% | 91.7% | 89.0% | 12/16 |
| **Voice, isolated enrolment** | **76.9%** | **66.7%** | **74.3%** | **6/16** |
| Duration and its powers | 44.8% | 62.5% | 49.3% | 2/16 |
| Channel and band levels | 44.8% | 66.7% | 50.3% | 0/16 |
| Nearby gap without labels | 57.3% | 56.3% | 57.0% | 5/16 |
| Voice, 500 ms isolation in training | 78.0% | 41.7% | 68.9% | 5/16 |
| Voice, 50 ms isolation in training | 89.5% | 41.7% | 77.5% | 6/16 |

The primary voice test met its preselected bar (p = .00245 on 99,999
joint sex-preserving graph permutations). A alone gave p = .00062,
B alone .278. The test is against shuffled relationships, not a
paired test against the quiet control. Top matches count only unique
winners. The gap uses the nearest eligible 160 ms without annotations
on the chosen channel, at least 300 ms from labels, within 15 seconds.
A gap was available for every example. Quiet gaps can be reused.

## Look at the mistakes

| Count | A | B |
|---|---:|---:|
| Available training pool, before holding out the day | 1,478 | 307 |
| Calls with correct identity | 2,921 / 5,468 | 944 / 1,348 |
| Correct both among true switches within a second | 222 / 516 | 31 / 69 |
| Correct both among actual partner switches | 56 / 157 | **1 / 18** |
| Predicted switches that were repeats | 865 / 1,338 | 118 / 176 |

48 test calls had no example of that bird in the training fold and
are errors. The false switches alone give a pooled 61.4% on the
ranking. Using the observer to remove these repeats, while keeping
the machine's identities, gives 83.7%. Keeping only correct IDs
gives 77.6%. Neither is a usable blind procedure. Filtering at
predicted probability 0.5 gave 78.8% but 0.8 gave only 57.6%.
The timing score in B depends on very few correctly identified
exchanges. It would be misleading to report a functioning listener
for that colony.

## Reproduce

The local audio subset and study annotations match 0328. The feature
extractor imports its level-normalized encoder. Cache parts and
predictions stay under the data directory. Run from the repository
root with the project BirdNET environment.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0343-voice-check
"$py" -I "$d/extract.py"
"$py" -I "$d/run.py"
"$py" -m pytest -q "$d"
```

The tests check waveform gain, nested overlaps, file boundaries, test
label independence, missing classes and agreement of the two timing
implementations. This uses a subset of the original study. Caller
estimation cannot remove observer selection at test time, inaccurate
training labels, proximity or unmarked noise. It starts with marked
segments, not a continuous audio stream.

**What changed.** Preserve the isolated voice model as a baseline.
First solve the false switches before treating high-ranked links as
evidence of individual exchanges.
