# 0447 · Can female calls reveal which visit came after a disturbance?

**The test failed on transfer.** Ten of 16 experimental pairs
were ordered correctly, falling to just **one of six** different
pairs with a naturally occurring disturbance. A secondary test
was stronger. When one of the two visits included food sharing,
the ratio of female begging duration to time together picked
that visit 12 times with one tie in 13 pairs.

[Plan](PLAN.md) · [Results](results.json) ·
[Food checks](../0457-which-visit-had-food/README.md)

## Same box, same partners

The earlier study of wild jackdaws found changes in the male's
behavior after its partner experienced a disturbance. Take the
male's last visit before and first after. Compare coded time
begging, chattering and making contact calls by the female,
each divided by time together. Estimate the mean signed change
in each variable from the other experimental pairs after
scaling the changes by their root mean square. Score each visit
by its projection on this direction, scaling the visit the
same way. Assign the higher-scoring visit to the later period.

As in the study, use experimental pairs where the female came
back before the male. For the natural cases and the remaining
male-first pairs, freeze the weights from all 16 training
pairs. No signal timing relative to any food transfer is
available. The calls are observer codes and demand no acoustic
inference from the model.

| Comparison | Held-out experimental / 16 | Natural / 6 | Male first / 8 |
|---|---:|---:|---:|
| **Three female duration ratios** | **10** | **1** | **1** |
| Raw durations | 10 | 5 | 2 |
| Counts | 11.5 | 4 | 1 |
| Count rates | 9 | 2 | 1 |
| Begging ratio alone | 9 | 2 | 1.5 |
| Chatter ratio alone | 11 | 3 | 2.5 |
| Male call ratios | 9.5 | 3.5 | 0.5 |
| Time together alone | 11 | 1 | 5 |

Ties contribute half. Refit after every combination of
whole-pair reversals. Of 65,536 assignments, 19,468 did at
least as well in the main training comparison. Of 64 swaps in
the natural cases, 63 scored as well or better. The reference
is a descriptive exchangeability check. The order of visits
was fixed by the study.

## Checks on the records

A correction to the initial analysis matters here. The local
catalog had the A and B treatment codes backwards. The authors'
analysis code specifies **B before, A after**. All 33 A rows
are visit 1 with a positive latency after the disturbance.
All 33 B rows are the final visit of the corresponding pre-period
with zero post-event latency. The script checks both. Reversing
every change in both training and test leaves the learned
accuracy unchanged. The direction of the fitted weights and the
fixed-direction checks have been corrected.

The first and last visits cover 33 pairs. The 30 pairs with
audio also have codes for male chatter in the whole-observation
table. Pair labels, condition, return group, recording code and
timing join across tables. Two boxes in earlier years have an
extra suffix in the visit table and one male-first pair has
a different date string. Keep the shared pair and recording
codes. No date predictor. Time together ranges from 1.755 to
712.67 s in the 22 primary pairs.

One row records **13.546 s of begging in 6.746 s together**.
The visit table confirms the short visit. The count and its
reported rate agree, but there is no defensible interpretation
of this duration ratio as a fraction. Retaining the recorded
value or capping at one gave the same classifications. Removing
the whole pair gave 5/15 experimental and 4/6 natural. The
apparent signal depends on one row and on how exposure is
handled.

## A different label on the same observations

In 22 primary pairs, predicting *less* begging per second after
a disturbance gave 9 wins and two ties. Among the nine pairs
with food sharing unchanged, that predicted correctly five
times with one tie. Among the 13 that changed, the visit with
food sharing had a higher ratio in nine experimental and all
three natural cases, with one experimental tie. The eight
male-first pairs included five changes, all in the same
direction as the food association. Male arrival order and
food sharing are entangled in that subset. All five of these
pairs shared food only on the earlier visit.

Run `python run.py` with the local tables in the
representation environment.

**What changed.** Avoid interpreting the difference in
begging as evidence for detection of a disturbance. Audit
food sharing as a separate, contemporaneous outcome.
