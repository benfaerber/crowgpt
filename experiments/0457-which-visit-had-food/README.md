# 0457 · Was food shared on this visit?

**A female jackdaw spent more seconds begging on the visit
with a transfer in 17 of 18 nest boxes. The last box tied.**
These are the pairs of visits where a male shared food with
his partner exactly once across the two visits, in the sense
of one visit coded positive. The number of transfers within
that visit is unknown. The couple spent *less* time together
on the food visit in 14 cases. The association also holds for
the rate of begging calls.

[Plan](PLAN.md) · [Results and 30 paired records](results.json)
· [How the disturbance test failed](../0447-distress-at-home/README.md)

## What the observers knew

During incubation at wild nests, observers scored the last
visit before a disturbance and the first afterwards. Their
behavioral key defines begging as soliciting food. It defines
food sharing separately by the transfer from male to female.
The observers were blind to treatment and could see feeding.
There is no time order between individual calls and the
transfer in these tables. The act of feeding could prompt
further begging, or help an observer recognize it. A male
with visible food may elicit calls before any transfer. A
claim to have decoded a call from sound would require a
different experiment.

This is a retrospective check. The association was noticed
in 0447. Visit order here uses the authors' analysis code
and the timing fields, with B earlier and A later. The label
counts within groups include five male-first pairs with
a transfer on the **earlier** visit only.

| Pairs with a change | Longer begging with food | Tied | Shorter |
|---|---:|---:|---:|
| Experimental disturbance, female first | 9 | 1 | 0 |
| Natural disturbance, female first | 3 | 0 | 0 |
| Male first | 5 | 0 | 0 |
| Food before, all groups | 9 | 0 | 0 |
| Food after, all groups | 8 | 1 | 0 |

The last two rows regroup the same 18 pairs. Dividing by time
together, capping the ratio at one, or using counts per second
gives the same ordering. Raw counts give 15 wins, two ties and
one reversal. Adding a single call to each no-food visit
breaks the rate tie against the food visit while preserving
all 17 wins. Female chatter per second gives one win and ten
ties. Male food calls per second give three wins and 13 ties.

Under independent swaps of which visit had food, two of
262,144 assignments match the begging result. Holding fixed
the before and after totals within each of the first three
groups leaves 360 assignments, one as strong. The male-first
group then has no freedom at all. Both references are
one-sided descriptive checks. Transfers were observational,
the measures are related and the outcome was selected after
looking at this study.

## If we only get one visit

On 60 visits from 30 pairs, 32 visits included feeding. A
fixed rule of *any* recorded begging calls 29 of them correctly
and flags eight of the remaining 28. Below, learn a cutoff on
other pairs by maximizing balanced accuracy, with the lowest
cutoff breaking ties. Also leave out each entire observation
group in turn. Allow nuisance measures to choose either
direction. Pool held-out predictions and average sensitivity
and specificity. Order can do poorly with small changes in the
training set since it is close to evenly split.

| Feature | Held-out pair | Held-out group |
|---|---:|---:|
| Any begging duration, fixed | 81.0% | 81.0% |
| Seconds begging | 85.5% | 81.7% |
| Seconds begging / time together | 83.5% | 79.9% |
| Count | 74.8% | 74.8% |
| Count / time together | 73.4% | 75.0% |
| Time together | 52.9% | 29.7% |
| Before or after | 21.9% | 33.3% |
| Male returned first | 61.8% | 50.0% |

Comparing *different* pairs in the same group and period,
the duration ratio ranks a visit with feeding higher 90.6%
of the time, equally weighting the five supported blocks and
splitting ties. The male-first post-period has no positives.

## Record checks

An independent join on box, study type and treatment matches
all 60 call and visit records to the original key. Each
positive has a corresponding whole-period transfer. Both
single-visit periods agree on presence. All 60 count rates
agree with the reported figures per 100 seconds. The 30 pair
codes contain 57 distinct marked bird codes without repeats
and three unresolved birds. Two box names recur in different
years with different pairs. The 18 comparisons use distinct
boxes and 35 distinct marked bird codes.

One visit reports more begging than time together and one
pair has a conflicting date across tables. Omit both pairs
and 15 wins and a tie remain. Four visits have duration but
zero count, confined to two natural pairs with food on both
visits. Omitting these two pairs as well leaves the same
comparison, and the presence rule gives 23 hits, seven false
alarms, 19 correct rejections and three misses.

Run `python run.py` with the same local tables as 0447.

**What changed.** Food sharing can account for a large
behavioral difference between visits. A useful next recording
would separate the moment food becomes visible, the starts of
the calls, and the handoff. A sound-only observer could then
be scored against a second observer using silent video.
