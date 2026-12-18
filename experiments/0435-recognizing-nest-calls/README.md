# 0435 · Which sound was chosen for the rook nest-call study?

**The sound model passed the planned test, but level and duration
already tell most of the story.** Given two clips of the same
female in the same recording, the model picked the selected nest
call 80.7% of the time. The microphone and levels gave 84.1%.
When length, level and channel were similar, the same sound
model scored **42.6%**, with few examples from some birds.

[Plan](PLAN.md) · [Results](results.json) ·
[Time matches](../0432-winter-to-the-nest/audit.json)

## Train only on the other colony

Both sounds use the boundaries and 50 ms clearance of
[0343](../0343-voice-check/README.md). Positives match the nest
study in time and identity. Controls are other calls excluding
these matches, disagreements and the three strings used in
[0433](../0433-around-the-nest-call/README.md). A call can go
unselected even if it is the same type. This is not a contrast
of confirmed behaviors.

Use logistic regression with C=10 on the standardized sound
representation and spectrum. Give both classes equal weight in
each female × recording cell, weighting cells by n1 × n0 /
(n1 + n0) within a female. Give every female equal weight.
For each female, rank every positive against every control
within each cell, ties half. Aggregate with the same weights.
There are 341 positives, 1,193 comparison clips and 55,970
pairings in 15 cells, from just five females in A and three in B.
B contributed **one recording**.

| Inputs or restriction | A | B | Both |
|---|---:|---:|---:|
| **Both sound blocks** | 83.6% | 75.7% | 80.7% |
| Pretrained sound representation | 85.8% | 80.6% | 83.8% |
| Spectrum | 83.3% | 55.9% | 73.0% |
| Microphone and levels | 85.0% | 82.5% | 84.1% |
| Length | 76.5% | 86.3% | 80.2% |
| Unmarked background | 47.7% | 34.6% | 42.8% |
| Both blocks, lengths within 50 ms | 68.3% | 62.6% | 66.2% |
| Both blocks, received levels within 3 dB | 62.7% | 63.2% | 62.9% |
| Both blocks, same channel | 83.8% | 77.5% | 81.4% |
| Both blocks, all three restrictions | 46.1% | 36.8% | 42.6% |
| Both blocks, clearance over 300 ms | 78.5% | 66.1% | 73.8% |

Each female exceeded 50% under the main rule. Only two of 256
assignments reversing case and comparison labels within whole
females scored at least as high with refitting (p = .0078). The
two are global opposites. This reference assumes exchangeable
directions of the class difference by female. Shared location,
annotation procedures and the choice of clear examples limit
that interpretation.

Restrictions in the table apply at test time with the original
per-pair weight, renormalizing within bird. Only 1,862 pairings
remain under all three restrictions. One female in B contributes
**a single comparison**, and another in A has just six positive
calls. No inference of reversed information follows from 42.6%.

## More examples from the observer's notes

Using just the additional nest notes as training positives gave
84.9% on selected cases in the other colony. Going the other
way gave 78.5% on those additional marks from seven females.
The note types are related to how the selection was made.
These checks cannot tell us what the sound conveys to a listener.

Run `python run.py` with the caches from 0343 and the local
annotations used in 0432. The sign comparison refits 40 distinct
training sets and scores all 256 combinations.

## What changed

Use the same matching rules at training time and test time.
A cross-colony split leaves shared cues to clip selection intact.
The first score is unsuitable as a field estimate of how
accurately the system can recognize a behavior.
