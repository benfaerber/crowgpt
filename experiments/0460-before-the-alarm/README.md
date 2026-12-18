# 0460 · Which call came five seconds before the alarm?

**Look at what the listener did in the gap.** A wild superb
fairy-wren spent a larger fraction of it scanning after a
seet call than after a parrot control in **26 of 30 birds**
in one experiment and **21 of 30** in the next. Seven of
the nine listeners new to the second comparison went the
same way. At the individual trial level this was a much
weaker clue. The final alarm elicited very different behavior
depending on the preceding call, especially for two-element
alarms.

[Plan](PLAN.md) · [Results](results.json) ·
[First moments](../0461-before-the-repeat/) ·
[Shared listeners](../0463-one-less-warning/)

## Which behavior tells us the most?

The study already established more vigilance after a seet
and a weaker later response to urgent aerial alarms. These
tests reconstruct treatment from paired and single trials,
including the costs of transferring the rule. Each adult heard
the two conditions in separate trials, in counterbalanced
order. The alarm came five seconds after the first call.
The later trial in each pair could be on another day.

Score the trial with more vigilance as seet. Also test
weaker reactions to the alarm in the published order of no
response, glance, scan, other flight, flight to perch and
flight to cover. Compare binary outcomes of flight and of
flight to cover. Each entry gives wins, losses and ties.
The percentage averages over birds in each territory, then
territories, with ties split.

| Higher score for seet | Urgent, two elements | One element |
|---|---:|---:|
| More vigilant before alarm | 26 / 4 / 0 · 89.8% | 21 / 9 / 0 · 72.2% |
| Weaker response to alarm | 20 / 2 / 8 · 80.1% | 8 / 9 / 13 · 51.9% |
| No flight | 17 / 1 / 12 · 76.4% | 7 / 2 / 21 · 60.6% |
| No flight to cover | 12 / 1 / 17 · 69.9% | 4 / 1 / 25 · 56.5% |

Vigilance increased from 70.5 to 83.7% in the first comparison
and from 72.7 to 80.7% in the second, averaging birds. Flipping
directions together for birds sharing a territory, 8 and 6,064
of 262,144 assignments respectively were as strong. These are
one-sided exchangeability references. The two tests share 21
birds. In the less urgent condition the nine new listeners
gave 75.0% across territories, clearing the last target. Four
listeners in three new territories gave four wins.

Across orders the first study gave 13/15 wins each. The next
gave 11/15 and 10/15. With dependent young, 13/15 and 12/21.
Without, 13/15 and 9/9. None of these subsets alone tests the
effect of offspring. Repeated listeners showed little consistency
in the size of their vigilance difference. Of 210 bird pairs,
109 kept the order across experiments.

## Prediction from a single trial

Fit the lowest threshold maximizing accuracy on one experiment
and test on the other. The treatments are balanced. Exclude
the entire test territory from training. Give the combined
model both standardized variables with logistic regression
and C=1.

| What was observed | Tested on two elements / 60 | Tested on one / 60 |
|---|---:|---:|
| Scanning in the gap | 40 | 37 |
| Reaction after alarm | 46 | 35 |
| Both | 46 | 35 |

Using all territories in the earlier study, the vigilance
cut was 87.0%. It found 10 seet trials out of 30 and
correctly rejected 28 controls in the later study. Large
individual differences in scanning can make a single value
difficult to read.

## Can we predict the bird's flight before the alarm?

Across 120 trials a logistic model given experiment, precursor
and order had a mean squared probability error of **.155**
when tested on new territories. Adding the measured vigilance
fraction gave **.157**. Omitting precursor gave .190, or
.187 with vigilance. The flight rates were 26/30 after the
control versus 10/30 after seet for two alarm elements,
and 7/30 versus 2/30 for one.

A listener showing a greater increase in vigilance also had
a greater drop in flight in 65.5% of comparisons at the same
order for two elements, but only 46.9% for one, splitting
ties. Within the two-element study, non-fleeing birds had
greater vigilance in 60.6% of comparisons after the control
and 42.8% after a seet. After the one-element study's
precursors those figures were 41.0% and 62.5%. No stable
individual-level cue emerges here. Scanning could mediate
some part of the effect without improving this model.

## Scope and checks

The 47 named birds in all three experiments map consistently
to 23 territories after case folding. One sex entry differs
across experiments. There are 18 territories in each of the
two studies here. Two dates in study 3 lie outside the stated
months. Excluding both date and order conflicts leaves 18 of
27 wins for vigilance and 70.6% equally by territory. We keep
the original observation order and dates. The results table
gives territory index, bird index, seet order, young present,
two scanning fractions and two ordinal codes, control first.

Video was scored with sound off and order hidden by renaming.
Field scoring supplied the destination for three unclear
flights in experiment 2. The binary field and consolidated
codes disagree twice in experiment 3. Trials were repeated
if the first call drove the bird to cover or more than 15 m
away. Each stimulus type had 16 exemplars. The identity of
the particular alarm track is unavailable in these two tables.

Run `python run.py` with the local archive.

**What changed.** Compare conditions within the same listener
when possible. Knowing the precursor improves prediction of
flight in these trials even when we can already see how much
the listener scanned.
