# 0438 · What one raven does in company and when separated

The time spent scolding in the group picked out the highest
ranking male and female in each of two starting groups. In the
single trial apart from the others it picked only **one of
four**. The planned comparison of each subject to its own
typical response failed the evidence threshold. This follows a
published finding of longer and earlier group scolding by
top-ranked birds. The published interaction between trial
type and rank was inconclusive.

[Plan](PLAN.md) · [Individual summaries and tests](results.json)

## The test of change

For each of 15 captive ravens, compare the fraction of a threat
presentation spent scolding while separated with each of its six
group fractions. A larger fraction scores one and a tie half. The
result is a single rank from zero to one per bird. We expected the
top bird to have a **lower** separation rank than its peers of the
same sex and original flock. Each of four strata gets equal weight.

| Stratum | Birds | Top minus peer mean separation rank | Win fraction |
|---|---:|---:|---:|
| A female | 5 | −.375 | .875 |
| A male | 3 | +.292 | .250 |
| B female | 3 | −.750 | 1 |
| B male | 4 | −.333 | 1 |

The top bird beat **78.1%** of peers, with 2.5 firsts of four.
Sixteen of 180 possible assignments of the four labels reached
this score (one-sided .089). The plan required ≥75% and ≤.05.
Changing to a difference of fractions from the group mean gave
75%, comparing the separation to only earlier or only later
group trials gave 68.8% each, and comparing later with earlier
group means as a control gave 50%.

Two of four top birds and six of 11 others increased over
their prior group mean. One top bird and six others exceeded
their group maximum. **Six birds had zero scolding in all six
group observations. Four of those scolded when separated.**
Those zeros were observed, not filled in. Every top bird had
at least one positive group fraction.

## Comparing the same dates

Larger group means alone beat **every peer** (one of 180 label
assignments), versus 52.1% for larger fractions apart. That
comparison has six observations against one. The six dates were
selected around each bird's separation, which took place on
different dates. Additional checks after scoring give the following.

* Restrict each top–peer comparison to shared dates. The top
  bird had a longer average fraction in 10 of 10 available
  pairs, sharing two to six dates each. An eleventh pair had no
  common dates. Shared days and individuals make these dependent.
* Omit any one of the 21 group dates from the original summaries.
  The same four birds always lead. The earliest two observations
  per bird give three correct first choices, the latest two give
  four. The split varies across birds and is a sensitivity check.
* All ranks here are the study labels. The social groups changed
  during the study. The reference distribution treats the birds
  within a stratum as interchangeable and gives a descriptive
  scale only. These birds also differed in experience.

## Who started?

The latency table has 81 usable rows and three rows without a
group or latency. Each of the 31 group exposures up to the latency
cutoff has at least one start, counting the merged flocks once.
Four first starts have tied times. Splitting credit equally, top
birds took **27.83 of 31** firsts over 17 dates (14 of 14 in A,
11.5 of 14 in B, 2.33 of three merged). Coded order gives 27.5.
Removing just one frequent leader cuts this to **15 of 30**.
In the 24 presentations with recorded starts in both categories
the top bird beat 84.9% of the other starts, averaging within
presentation first. That comparison ranges from 79.9% to 94.8%
leaving out one bird. All these trials reuse subjects.

The two tables have different coverage. Of the 71 group duration
rows on dates covered by latency, 70 agree on whether a positive
duration has a start. We keep the one discrepancy in the original
tables and never fill missing duration from a missing latency.

With the local archive available, run `python run.py` with NumPy.

## What changed

The group observations carry most of the rank information here.
A silent bird might scold in another setting. The presenter was
constant during separations and varied across group trials, and
separated birds could still hear the group. These records cannot
establish that other ravens suppress scolding or replicate the
different intervention in 0437.
