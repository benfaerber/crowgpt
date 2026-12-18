# 0504 · The closest call

**No clear difference at this scale.** On the final call
of a triple, the average wait rate was **49.61%** when the
same type came immediately before it and **49.53%** with
one intervening call. Six listeners favored each direction.

[Plan](PLAN.md) · [Results](results.json) ·
[Longer timescale](../0503-two-older-rules/)

## Trial order

Take disjoint triples of starts on each undisputed date,
beginning with the first start. All must be ineligible for
food and have named voices. The third voice must differ
from both preceding ones. Call its type A. The other two
must be A and a different type B. Count waits on the
third trial. Calculate differences within listener and
average listeners equally. Retain even very fast
interruptions to limit dependence on earlier choices.

| Sample | Triples | A B A | B A A | Immediate minus separated |
|---|---:|---:|---:|---:|
| Primary | 4,249 | 49.53% | 49.61% | +0.08 pp |
| Only accepted probes | 3,349 | 57.96% | 58.59% | +0.63 pp |
| Three accepted starts | 2,211 | 60.81% | 61.45% | +0.64 pp |
| First probe filename | 2,596 | 49.50% | 50.55% | +1.05 pp |
| First 200 starts | 1,146 | 54.41% | 54.40% | −0.01 pp |
| Later | 3,103 | 46.35% | 47.25% | +0.90 pp |
| Repeat named voice on A | 365 | 44.31% | 43.62% | −0.68 pp |
| No voice restrictions | 5,445 | 49.69% | 49.39% | −0.29 pp |
| A paid yesterday¹ | 230 | 73.35% | 73.83% | +0.47 pp |
| Another type paid¹ | 2,130 | 49.95% | 46.48% | −3.47 pp |

¹ Only the switch days from 0471. Differences from
unrounded values. The four boxes gave differences from
−0.55 to +2.36 points.

The pooled counts were 986/2,125 and 967/2,124. The
probe type distribution was similar by order (chi-square
p=.61) and mean relative day positions were .492 and
.509. A trial *before* the triple gave −.98 points as a
negative control. The chance of an interruption in under
half a second on the probe changed by +.26 points.

Reassign the order of the preceding two within listener
keeping each listener's totals fixed. The conditional
count of immediate waits per listener is hypergeometric.
Including the observation, 96,275 of 100,000 draws were at
least as extreme in either direction. The middle 95% of
the shuffled differences lay between −3.26 and +3.24
points. This reference assumes exchangeable order and
fixed session lengths. Shifting the start by one or two
trials gave −3.61 and −1.80 points in overlapping samples.
None of the planned primary criteria was met.

## Previous choices can be misleading

Breaking out cases where the bird waited on the preceding
A gives a difference of −8.12 points. When it interrupted
the preceding A it is +4.07. The larger differences occur
when its choices on A and B differed.

| Earlier actions | Triples | Difference |
|---|---:|---:|
| Both waits | 1,029 | +0.34 pp |
| Both interrupts | 1,415 | −0.21 pp |
| Wait only on A | 876 | −15.17 pp |
| Interrupt only on A | 929 | +10.69 pp |

The latter two comparisons swap the order of a wait and
an interruption along with the call order. They also
condition on the bird's behavior *after* receiving each
sequence. Behavioral persistence or alternation could
produce a contrast. They do not establish that waiting
and receiving no food changed the response to that type.

Run `python run.py` after 0469 with 0471 available.

**What changed.** Keep the negative single-step result.
Separate the sequence of choices from the sequence of
signals in any trial-level explanation.
