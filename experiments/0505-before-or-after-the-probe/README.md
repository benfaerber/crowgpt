# 0505 · Before or after the probe?

**Neither study passed.** A match to a recent foil,
relative to a match to an upcoming foil, was associated
with **+0.84 percentage points** of waiting for another
call of the same type in one study and **−0.81 points**
for the same caller in the other. We predicted decreases
of at least a point in both. An immediate effect of this
size would be hard to see here.

[Plan](PLAN.md) · [Numbers](results.json) ·
[One intervening trial](../0504-the-closest-call/)

## How to put a control in the future

Start from raw trials. In each complete block of 40,
pair the first start with the 21st, the third with the
23rd and so on. For each such pair of **unrewarded**
starts, take every intervening even-numbered unrewarded
start as a probe. Require that the probe matches exactly
one member of the pair. It is one to 19 starts after
the first and one to 19 before the second.

* [Type task](../0469-decisions-on-the-last-day/).
  Match call type across different named voices. Require
  three known voices and the probe voice to differ from
  either endpoint. Exclude disputed dates.
* [Identity task](../0479-one-voice-two-sounds/). Match
  speaker, requiring the probe filename to differ from
  either endpoint. Split recorded sessions at task changes
  and exclude mixed-type runs.

Subtract the mean for even-positioned foil decisions in
the session from each probe's binary wait indicator,
double it and use positive sign if the match came earlier,
negative otherwise. Under equally likely orders the
contrast estimates earlier minus later. Average within
listener then give listeners equal weight. Each probe can
occur more than once.

| Study | Probe uses | Unique probes | Pairs | Earlier match | Upcoming match |
|---|---:|---:|---:|---:|---:|
| Type | 30,613 | 23,611 | 17,171 | 6,995/15,360 | 6,854/15,253 |
| Identity | 31,109 | 19,386 | 11,027 | 6,588/15,699 | 6,481/15,410 |

Rates from the pooled counts can differ from equally
weighted rates. Without centering or doubling, subtracting
wait rates and averaging across listeners gave +0.96
and −0.70 points.

## Dependence and order

Reverse the two endpoint assignments at random, using
a **single sign per pair** even when it contributes to
multiple probes. Keep probe positions and choices fixed.
This tests a sharp null under exchangeability of order
and fixed session lengths. The task may cycle through
exemplars or stop at informative times. The second test
flips whole listeners under independent symmetric effects.

| Check | Type | Identity |
|---|---:|---:|
| Listeners negative | 4/12 | 12/20 |
| One-sided pair tail, including observation | 18,175/20,000 | 2,203/20,000 |
| Middle 95% under pair shuffle, pp | −1.24 to +1.25 | −1.29 to +1.28 |
| Whole-listener lower tail | 3,381/4,096 | 167,492/1,048,576 |
| Two-sided imbalance in which side matched | 18,048/20,000 | 2,718/20,000 |

## Other windows

All entries are percentage point contrasts. The first
control uses probes from the same number of starts
*before both* endpoints. The parity check exchanges
the probe and endpoint positions. Both checks reuse
material.

| Selection | Type | Identity |
|---|---:|---:|
| Before both | +1.33 | +0.93 |
| Reversed parity | −0.18 | −0.76 |
| Allow repeated voices or filenames | +0.63 | −0.97 |
| Probe passes timing filter¹ | +0.86 | −0.55 |
| Probe and both members pass | +0.81 | −0.55 |
| First 200 probe positions | +0.91 | −0.46 |
| Later | +1.02 | −0.09 |
| Starts 6 apart | −1.28 | −2.40 |
| 10 | −1.70 | −1.02 |
| 20 | +0.84 | −0.81 |
| 40 | +0.10 | −0.62 |
| 80 | −0.58 | −1.02 |

¹ Use the 0469 accepted flag for the first study. In the
second, remove interruptions faster than half a second.

For the first study, matching by family with a different
type and speaker gave +0.28 points. Matching by speaker
on a different type gave +0.50. For the second, comparing
only **reward-eligible** endpoints and probes gave +10.63
points on just 464 uses. That exploratory subset is
small and distinct. Neither it nor a selected short
window rescues the specified comparison.

Run `python run.py` after 0469 with 0479 available.

**What changed.** Avoid inferring a consistent decrement
per presentation from multi-day training effects. The
two short-term tests have yet to establish that process.
