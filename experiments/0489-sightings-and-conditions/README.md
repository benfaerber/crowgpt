# 0489 · Sightings and conditions

**The paired audience association survives matching on which
visit was quieter and which was closer.** In the chaffinch
predator-playback experiment, 12 of 18 rain call responses
coincided with a female sighting. Holding fixed the numbers of
responses per territory, per predator, on quieter visits and on
closer visits leaves **127** possible assignments. Only **one**
has 12 overlaps. This result concerns the timing of a sighting
and a call within the same visit. Their order is unknown.

[Plan](PLAN.md) · [Analysis](visible.py) · [Numbers](results.json)
· [Conditional method](../0488-who-was-in-view). Run
`python run.py` using the inputs and dependencies of 0488.

## Two simulated predators per territory

Pair by location independently of the territory ID, keeping
locations out of the results. The same 20 pairs and conditional
distribution are recovered. Twelve territories changed outcomes
between visits. The remaining eight have no choice given the
response totals, though they can contribute to the counts.
Each tail compares the number of overlaps to the assignments
of responses under the corresponding fixed margins model.

| Overlap with rain-calling | Observed | Expected | Upper tail |
|---|---:|---:|---:|
| Female visible | 12 | 8.00 | .0051 |
| Quieter visit | 10 | 9.00 | .5000 |
| Smaller initial distance | 9 | 8.83 | .6894 |
| Earlier relative to sunrise | 10 | 9.00 | .5000 |
| First visit of two, 19 reliable dates | 9 | 8.45 | .6082 |
| Visible, fix quieter count | 12 | 8.17 | .0100 |
| Visible, fix closer count | 12 | 7.94 | .0029 |
| Visible, fix quieter and closer | 12 | 8.06 | .0079 |

Reverse each of the 40 sighting flags separately. Recompute
the basic female overlap test each time. The largest tail is
.0253. Reverse each response flag separately and redo the
conditioning on the new totals. The largest tail is .0164.
Correlated or systematic observation errors are still possible.

## Which visit had the call?

Hold out an entire territory. Fit the conditional logistic
model on the rest, with stimulus, initial distance, time after
sunrise and noise. Add female visibility and compare the
probability assigned to the actual allocation given that
exactly one of the visits had a response. Repeat for all
informative territories. The model has one unit of ridge
precision per training standard deviation. The original
predator identity and the conditions were known inputs.

| Model | Higher probability on correct visit | Total log loss in bits |
|---|---:|---:|
| Coin flip | Six expected | 12.00 |
| Conditions without sighting | 6/12 | 15.36 |
| With sighting | 10/12 | 6.17 |

The extended model improved the assigned probability in ten
territories. It still chose the wrong visit in two. The sighting
was measured during the experiment. This is a retrospective
classification with observations on both visits.

## Does time in view matter in the natural observations?

Use the recorded fraction of each observation block with a
sighting. Sum those fractions over rain-calling blocks. Compare
to 99,999 allocation draws, holding the number of calling
blocks fixed within each session and their global coincidence
with any predator detection fixed. Reverse the roles to test
the predator fractions. Count the compatible completions at each
step to sample uniformly. The binary comparisons reproduce the
exact denominators of 0488, and simulated tails agree to .003.

| Data | Female sum vs expected | Upper tail | Predator sum vs expected | Upper tail |
|---|---:|---:|---:|---:|
| 169 blocks | 7.82 vs 6.74 | .0389 | 7.77 vs 5.59 | .00003 |
| 128 blocks in four-block sessions | 4.65 vs 4.45 | .3372 | 4.44 vs 2.94 | .00019 |

Condition on the number of rain-calling blocks per session and
predict their allocation from predator fraction, time of day and
fraction with another male singing, leaving one of five territories
out each time. Adding female sighting fraction cut total log loss
from 42.63 to 41.59 bits across 24 varying sessions. Four of
five territories improved. Restricting to sessions with the
reported four-block design left 19 varying sessions. Loss
**increased** from 32.47 to 34.13 bits. Three of five improved.

## What changed

The visibility pattern in the paired predator visits appears
robust to several alternative explanations. The observational
data support predator association more consistently than
female visibility. The model assumes exchangeability under
fixed margins and does not adjust for unmeasured events between
visits or within a session. A female could come into view after
the male calls. This cannot establish the addressee.
