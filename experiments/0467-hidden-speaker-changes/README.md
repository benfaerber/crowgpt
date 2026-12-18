# 0467 · The voices between the marks

**Three calls by one female were also five calls by a
pair.** In a recording of captive rooks the nest study
selected three calls by the female. A broader survey of
the same sound also marked a short call from her partner
in each gap. The same problem arose in a second colony.
The studies had different goals. Good examples of one
bird's voice can leave out exactly what we want to hear
when looking for interaction.

[Plan](PLAN.md) · [Results including both timelines](results.json)
· [Linking the recordings](../0432-winter-to-the-nest/)
· [Grouping in wild birds](../0466-next-few-calls/)

## Two annotations of the same passage

Here are the boundaries in milliseconds from the first
start, rounded to the nearest millisecond in the broader
table. The two intervening calls lasted 193 and 211 ms.

| Caller | Start | End | Selected for nest study |
|---|---:|---:|---|
| Focal female | 0 | 430 | Yes |
| Partner | 921 | 1,114 | No |
| Focal female | 1,360 | 1,776 | Yes |
| Partner | 2,275 | 2,486 | No |
| Focal female | 2,625 | 3,349 | Yes |

In the second colony, five calls from another female in
about five seconds include two short calls by her partner
and two other calls by the female in between. These are
the only two nonoverlapping examples of a named switch
between apparently single-bird marks in this comparison.
The second is outside the [18-call example](../0434-two-nesting-females/)
and involves different birds. The names are observer
attributions. No evidence of how intentional either
sequence was follows from the labels.

## How often does the choice of table matter?

Use seven recordings and 350 matched calls with the same
identity, excluding six disputed attributions. Keep the
anchor fixed. Take the next four positions at most, in the
same file, ≤2 s between successive starts and ≤6 s total
start span. The three choices below determine which starts
are available to the grouping rule.

| What can be added | With additions | Named switch present | Partner present | Repeat / named additions |
|---|---:|---:|---:|---:|
| Selected calls | 113 | 0 | 0 | 208 / 208 |
| Broader survey, every mark | 178 | 32 | 20 | 392 / 450 |
| Broader survey, named non-song calls | 172 | 32 | 20 | 389 / 447 |

Including all marks, the next addition was a repeat in
149 cases, a partner in 11, another identified bird in ten
and something else in eight. Count individual additions
with reuse. A missing event can break a chain or make room
for a more distant addition. Of 350 anchors, 113 had
additions in both views.

## Hold the endpoints fixed too

Require a run with at least one addition and one consistent
identity across all selected positions in **both** tables.
Keep only the intervening positions in the broader table.
Of 113 selected runs, 109 qualified. Eight had additional
marks inside. Four had a named change, all to a partner.
Taking the first eligible run and skipping all its positions
before starting the next yields 62 disjoint runs. Four had
intervening marks. Two had a named change, one in each
colony. Both originally contributed twice to the 109.

## Try the rule throughout the broader survey

Use [0340's](../0340-social-timing/) 10,621 named, non-song
calls across 28 dates as anchors. Include all marks after
them in the timing rule. For colony A, 2,324 of 5,631
groups with additions include a different named caller.
In B that is 557 of 1,554. The repeat fractions among
identifiable non-song additions are **69.6% and 66.3%**,
well below 0466. The two wild populations differ in other
ways too, so we cannot extrapolate a correction factor
from these captive birds. Run `python run.py` using 0432's
local annotation tables.

**What changed.** Keep an event track alongside the examples
selected for identification. Evaluate whether a change in
speaker was missed before assigning a whole run one name.
