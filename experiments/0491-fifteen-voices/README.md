# 0491 · Sort all fifteen calls into groups

**About two out of five sets of 15 wild rook calls were
sorted perfectly by nest** given three nests and five
examples per nest. The loudest or quietest calls were
sometimes informative. The whole-call comparison beat
either level or duration alone. In jackdaw contact calls
the first 75 ms did even better than the whole call.

[Plan](PLAN.md) · [Results](results.json) ·
[Three or five?](../0490-counting-across-species/) ·
[Across sessions](../0492-voices-across-sessions/)

## All memberships correct at once

Each example is a shuffled set of 15 different labeled
calls sampled without replacement within bird, on a
single date or recording group. Only the sounds and
number and size of the groups are given. Use exactly
the same 1,000 independent draws per count per group
as in 0490, averaging by recording group or date, then
site. Jackdaws are seven and five eligible males producing
harmonic calls in two recording groups. The wild rooks
are named nests of 5–12 females on four dates at site A
and 9–14 on two at B. All are observer-selected examples.

| All 15 correctly assigned | 3 jackdaws | 3 nests | 5 jackdaws | 5 nests |
|---|---:|---:|---:|---:|
| **Joint solution, full call** | **27.05%** | **40.35%** | **8.50%** | **18.14%** |
| Strongest tenth of solutions | 70.00% | 85.50% | 18.50% | 43.00% |
| First 75 ms | 32.20% | 17.89% | 11.65% | 6.09% |
| Duration | 9.65% | 2.09% | 0.55% | 0.10% |
| Level | 0.30% | 6.09% | 0 | 0.18% |
| 0458 nearest lists on same sets | 0.10% | 0.14% | 0 | 0.10% |
| Scramble labels before drawing | 0 | 0 | 0 | 0 |

Each correct result is one particular division among
126,126 for three and 1,401,400 for five. The comparison
to independent [neighbor lists](../0458-three-or-five/)
on these exact draws was added after the main test.
It requires every call to rank all its same-bird neighbors
before any other call. A uniform random partition would
on average match about once per 126,126 or 1,401,400
draws. A uniform partition is a weak baseline. The
artificial balance, selection of calls and repetition
within bouts all help. The primary full-call objectives
had no ties. The more generous rule counting any tied
optimum as correct increases duration-only exact scores
to 9.80%, 2.19%, 0.60% and 0.13%.

| Primary measurement | 3 jackdaws | 3 nests | 5 jackdaws | 5 nests |
|---|---:|---:|---:|---:|
| Adjusted Rand index | .565 | .663 | .490 | .559 |
| Fraction of true links recovered | 68.9% | 75.9% | 56.3% | 62.2% |
| Nearest list link recall | 63.1% | 67.5% | 52.5% | 57.0% |
| Calls whose entire group is correct | 40.2% | 52.6% | 39.6% | 47.0% |
| Range of perfect sets by date | 22.7–31.4% | 30.6–68.1% | 3.8–13.2% | 10.8–55.2% |

All four primary cells cleared both the .30 adjusted Rand
and the 1% perfect threshold and beat both simple controls.
Within one recording the rook scores on all 15 were 40.4%
for three and 16.5% for five. Shuffled adjusted Rand
indices ranged from −.0124 to .0047.

## How to exhaust over a million groupings

Use the [0445](../0445-follow-the-voice/) mean absolute
differences of standardized embedding and spectral features.
Minimize the sum of distances within groups. Take the lowest
remaining index, form all possible groups containing it,
then append the best grouping of the unused calls. A bit
mask represents the unused indices. Each subproblem needs
to be solved only once. Carry the runner-up through the
same recurrence. For example, each group of three leaves
a smaller problem and the resulting graph has just 34,521
edges for five groups.

Any additive effect of call i on all its pairwise distances
appears four times for three callers or twice for five,
regardless of the grouping. Remove such effects and scale
by the residual RMS to compare the gap between first and
second place across draws. Larger gaps picked the strongest
tenth per recording group and count. They are rankings,
not probabilities. For five nests at site A, one
date gave 98 perfect sets out of the top 100, the
other dates 41, 52 and 43. For five jackdaws in T5 even the top tenth
had only seven perfect solutions out of 100.

Run `python run.py` with 0490's inputs and Numba. Tests
check exhaustive agreement through a 15-call case, exact
recovery on ideal groups, ties and additive offsets.

**What changed.** For a design with known repetitions,
score entire assignments. Independent nearest lists rule
out many correct solutions through a single incorrect
link. This experiment assumes the count and makes no
claim that the animals sort calls this way.
