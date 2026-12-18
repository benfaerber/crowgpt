# 0529 · Who called, from the tracks alone?

A model fitted on other birds picked the labeled caller
on **41.6%, 49.8% and 45.7%** of clips across three
groups. Eight of ten callers beat uniform choice. Both
targets passed. Much of the information is in posture or
shape, and some remains when labels are intentionally
misaligned.

[Plan](PLAN.md) · [All counts and scores](results.json) · [Overlap audit](../0524-whose-voice-overlaps/README.md)

### A silent test

Use the supplied 3D tracks of beak, head, tag, tail
base and tail tip from all 33,625 main windows. The
durations, time of occurrence, tracking and candidate
identities are supplied by an instrumented system. Use
no audio or radio features. Keep all candidates,
including one in C with no recorded calls.

Fit histogram gradient boosting classifiers predicting
a positive vs negative candidate from features of its
track and ranks among the birds present. Score the
highest candidate with fractional ties. Train on all
labeled rows from the other two groups. This is an
independent analysis, with no attempt to reproduce the
published train/validation fractions or official scores.

| Input | A, 16,219 | B, 11,577 | C, 5,829 |
|---|---:|---:|---:|
| Uniform choice | .250 | .333 | .250 |
| Fastest beak relative to head | .210 | .294 | .220 |
| Landmark speeds, acceleration and displacement | .351 | .448 | .359 |
| Changes in relative positions within a bird | .351 | .460 | .376 |
| Mean distances and vertical differences | .402 | .493 | .438 |
| All features together | .416 | .498 | .457 |
| Full score, >10 ms clear | .419 | .501 | .458 |
| Full score, ≥20 ms shared | .385 | .482 | .313 |

One bird in A scored 13.0% and the rare caller in C
19.6% across 56 labels. Day scores in A range from
19.3% to 48.2%. The last cell for shared calls in C
contains just 16 events.

### Could this be a preference for one bird?

Move the labels by half a file in event order, excluding
files with only one event. Scores remain .349, .400 and
.395 versus random candidate controls of .250, .333 and
.262. Even unfamiliar individuals can have stable roles,
and an expression, posture or tracking difference can
persist through a bout.

Pair each earliest unused call with the next unused one
from a different bird in the same file. Can the model
match both voices to the two clips by the sum of the
scores? A fixed favorite ties. Results were .591 across
5,601 pairs, .613 across 4,128 and .695 across 874.
Pooled accuracy was .608. Mean shape alone got .600,
motion relative to the body .579 and raw beak speed
relative to the head .457. These same-file comparisons
do not hold behavioral activity or calling context fixed.

Run `python run.py` with 0524's inputs and scikit-learn.
The per-candidate scores remain in the corresponding
local experiment directory. Tests check translation,
candidate order, static tracks and same-file assignment.

**What changed.** Include a shape and posture baseline
when testing acoustic attribution. Do not assume that the
most active bird called.
