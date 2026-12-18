# 0448 · Same number of calls, different numbers of callers

**Pooled across both colonies, five voices drew more wild
jackdaws at nine locations, fewer at five, and the same number
at two.** This gives 62.5% with ties split, short of the
[planned 70%](PLAN.md). The original study found a positive
effect with adjustments for responsive scolding and other
factors. Order strongly affected what we could see in the
unaltered counts. A higher response to a solo caller in
one colony is especially easy to misinterpret.

## Design

Three visits per location, in randomized order. Every track
had 15 different scold calls, broken into three bouts of five,
at the same spacing. One recorded male gave all 15 calls, or
three gave five each, or five gave three each. A recruit
approached within 20 m or circled over the speaker. All 144
caller memberships and associated counts agree across two
tables covering 48 playbacks and 21 recorded males. The
published method and the table differ on the latest hour of
the day. One entry is 20. Keep it. No acoustic files here.

| Colony | Solo total | Three | Five | Five beats one | Ties | Mean difference | Median difference |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 49 | 85 | 185 | 6/8 | 1 | +17.0 | +6.5 |
| B | 132 | 80 | 43 | 3/8 | 1 | −11.1 | −3.0 |
| Both | 181 | 165 | 228 | 9/16 | 2 | +2.9 | +3.5 |

Totals sum observations. The same wild bird may return. Three
beat one at 8/16 and five beat three at 8/16, with one tie
in each comparison. At four locations recruits increased
strictly with number of callers. Five came strictly first at
five locations and one strictly last at eight.

## Why keep the visit order?

First visits drew 326 recruits, second visits 179 and third
visits 69. First beat third at 12/16 sites, with one tie.
Season and earlier exposure could both matter. In B alone,
the first visit drew 162, the second 49, the third 44. The
solo track came first **six** times and the five-caller track
**never** came first. Spread those eight actual schedules
uniformly over the eight observed sequences of counts. The
expected difference for five minus one, if treatment has no
effect, is

```
(first, second, third) mean counts  =  (20.25, 6.125, 5.5)
visits with five minus one          =  (−6,       4,   2)
expected total difference in B      =  −86
observed total difference in B      =  −89
```

A is different. Solo and five had identical visit-order
frequencies there, so this reference expects zero, versus
+136 observed. An exploratory additive count model with a
separate intercept per location and visit effects per colony
gave five minus one of +17.0 in A and −0.55 in B. That
sensitivity analysis depends on model assumptions.

## Exact references

| Comparison for the pooled results | Assignments | Rank p | Total p |
|---|---:|---:|---:|
| **Exchange one and five at each site** | 65,536 | .212 | .344 |
| Also preserve how often five preceded one in each colony | 448 | .045 | .049 |
| Also preserve those counts separately for each position of three | 8 | .125 | .125 |
| Permute all three within site | 2,821,109,907,456 | .171 | .307 |
| Redistribute complete observed schedules within colonies | 1,411,200 | .036 | .014 |

The first two were planned. The third and fifth are additional
checks after seeing the order imbalance. The first three hold
the three-voice visit fixed. The last two test a joint null
including three. Count assignments meeting or exceeding the
observed difference in wins minus losses or total recruits,
including the original. For each row of the three-treatment
table, count concordant minus discordant pairs and add over
locations. The result was +6 out of a possible 48, p = .249
over all permutations or .057 for the observed schedules.
Calendar order agrees with visit order throughout. These are
one-sided references under the stated exchangeability, with
no effects of earlier treatment assignments on later counts
under the sharp null. Overlapping birds and locations limit
generalization. The variation among these tests makes the
conclusion sensitive to conditioning.

## Where the big groups came from

Every time a recruit scolded during just one of the two
presentations, **that track drew more birds** (8/8). Four
times this happened with five voices and four times with
one. All eight occurred on the earlier of the two visits.
The only four sites where five preceded one are exactly the
four with responsive scolding for five. Scolding is itself an
outcome. More birds can also mean more chances for scolding.
Of the eight pairs with neither response, five had more
recruits for five voices, one for one, and two were tied.

Where the solo caller was among the five, the five-voice track
won 5, lost 1 and tied 1. Otherwise it won 4, lost 4 and tied
1. Removing one location at a time gave rank scores from 60%
to 66.7%, and mean count differences from zero to +6.8.
Removing locations with a particular recorded male in either
track gave ranks from 45% to 85% on 9–15 remaining locations.
Recognition of specific individuals and discrimination of
overall variation in sound remain compatible explanations.

Run `python run.py` with the two local tables. [All results](results.json)
include the order and outcomes of all 16 triplets. The small
[tests](test_recruits.py) check the exact counts by brute force.

**What changed.** A useful future comparison would balance
the orders exactly in each colony and measure the first arrival
before any amplification by recruits. Keep all sites when
evaluating the effect of assigning a track.
