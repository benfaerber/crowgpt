# 0458 · Are there three voices or five?

**The rule calls too many groups five.** It got only
36.5% of three-voice samples right in jackdaws and 28.6%
in wild rooks. Recognizing that a sample is more diverse
than another is easier than reading out a count.

[Plan](PLAN.md) · [Results](results.json) ·
[Jackdaws](contact.json) · [Wild A](a.json) · [Wild B](b.json)
· [Which group is more diverse?](../0449-counting-voices/)

## Exploit the known repetition pattern

As in 0449, compare sets of 15 different calls. Look at
one set in isolation, with no identities or order. Three
different birds contribute five calls each, or five birds
contribute three each. We know the number of calls in the
set, the possibilities and this exact balance. The jump
between the second and third nearest voices to each
example might be large for five birds. With three, look
between neighbors four and five.

Use the untrained full-call dissimilarity from 0449. For
each call take the difference between the first and second
jump, divide by the range in the 14 neighbor distances
and average over the 15 calls. Positive predicts five,
negative three, ties split. Also compare each pair of
groups, crediting the one with the higher value as five.

Sample 1,000 times per group over the two recording groups
of harmonic jackdaw contact calls and four and two dates
of wild rook nest calls at A and B respectively. Require
five birds with five or more examples. Sample the birds
and calls without replacement in each set. The first three
birds and three examples per bird are shared between sets,
with the positions shuffled independently. All eligible
birds can contribute to either group, without 0449's
minimum of 15 calls for a focal. Average by recording group
or date then colony. Draws reuse the same sounds.

| Main outcome | Jackdaws | Rooks |
|---|---:|---:|
| Correct on three | 36.5% | 28.6% |
| Correct on five | 89.3% | 87.5% |
| Balanced accuracy | 62.8% | 58.0% |
| Higher score on five of two groups | 65.0% | 62.1% |

Neither species reached 65% balanced accuracy with at least
55% for both counts and better than duration and level.
The primary decision had no ties.

## Does that reflect a recovery of the individual birds?

| Full list of same-bird neighbors | Jackdaws | Rooks |
|---|---:|---:|
| All four right, three voices | 20.9% | 23.7% |
| Both right, five voices | 30.0% | 33.3% |
| All 15 lists right, three voices | 0.05% | 0.11% |
| All 15 lists right, five voices | 0% | 0.11% |

Although 63.1% of single nearest links were correct among
the four nearest in jackdaw trios and 67.1% in rook trios,
the fraction getting all four right is much smaller. For
five voices the individual links scored 52.8% and 57.2%.

## Sensitivity of balanced accuracy

| Change | Jackdaws | Rooks |
|---|---:|---:|
| Use 0445 weights, full | 62.5% | 55.6% |
| Use 0445 weights, first 75 ms | 69.0% | 52.0% |
| Duration | 53.1% | 52.6% |
| Level | 49.6% | 56.6% |
| Compare local link densities | 55.5% | 59.1% |
| Independent draws of both sets | 62.5% | 58.1% |
| Uneven counts | 52.9% | 53.2% |
| Scramble labels before forming sets | 49.7% | 49.4% |

For the first 75 ms, jackdaw performance on three voices
was still only 46.3%. The link-density method asks how
often each call and its closest two choose each other,
then compares to the corresponding fraction for four.
Uneven counts used 3/5/7 and 1/2/3/4/5, with one fewer
eligible date at A. The scramble is one fixed shuffle per
group. Within individual recordings rook accuracy was 59.3%.
On examples with unmarked 75 ms pre-onset patches, the
full sound gave 57.2% and the control 50.3%.

Run `python run.py` with 0449's inputs.

**What changed.** Keep separate scores for each possible
count. A high score on five alone is a poor sign when
the decision rule also predicts five on most trios.
