# 0372 · Does the jay clue predict a wait to feed?

**Neither test passed.** In [0371](../0371-seen-or-heard/README.md),
wah counts carried information about what researchers presented.
Here those counts offered little evidence about how long a particular
flock would wait to resume feeding after accounting for site and
raptor identity.

[Analysis plan](PLAN.md) · [Results](results.json)

## The two stimulus codes

The latency table has auditory treatments labelled Wah and Wek.
Take only complete, unique pairs sharing house, state, replicate
and printed field season. There are 26 blocks at 17 sites.
The wait was longer for Wah in 9, shorter in 13 and tied in 4.
The median block difference was −4 s. The mean was +3.9 s across
blocks or −9.0 s with sites weighted equally.

Give a tie half and a house one vote. Wah scored **43.1%**
(95% site interval 23.5–63.2%). Among 131,072 assignments swapping
the codes together within each house, 99,328 scored at least as
high (upper tail .758). The two states scored 33.3% and 50.0%.
Ignoring field season gave 43.6%, capping at 420 s gave 43.1%
and excluding all pairs with either wait at least 420 s gave 39.6%.

The source note does not explain the construction of these stimuli.
In particular the comparison cannot identify the effect of increasing
the rate of a given call in a natural alarm sequence.

## Are bigger local changes reflected in longer waits?

Use the three raptors shared by both modalities. The tables have
inconsistent season codes and one different visual site code.
Match a unique waiting time to a unique response using house,
state, replicate, stimulus species, cue and exemplar. Never repair
a mismatch by hand. There are 101 joined rows and 30 complete
three-raptor blocks. Keeping the lowest available replicate within
each house and modality gives 22 blocks at 18 sites.

Consider the difference between the response to a goshawk and a
pygmy owl, then compare this difference at two sites in the same
state under the same cue type. Does the larger change in wah total
come with a larger change in feeding latency? Use log(1 + value)
on each measurement and score all three raptor contrasts. Additive
site and species effects on this scale cancel. Ties count half.

| Comparison | Site pairs | Agreement |
|---|---:|---:|
| **Wah during, within state and cue** | 76 | **48.5%** |
| Auditory only | 66 | 47.2% |
| Visual only | 10 | 56.7% |
| Require exact season code too¹ | 10 | 56.7% |
| Original measurement scales | 76 | 53.9% |
| Wek during instead | 76 | 50.2% |
| Wah afterwards | 76 | 47.1% |

¹ This adds the printed field season. The latency table has no
separate calendar year. Only five houses contribute to this check.

The primary interval was 37.4–59.0% from 20,000 house resamples.
Reassigning the latency profiles as three-species units among houses
in each state and cue stratum gave p = .618 in 19,999 draws. The
two Holm-adjusted probabilities were 1. Dependence across modalities,
small samples, ties and possible mismatches limit interpretation.

Without subtracting species effects the ordering agreed 59.1% of
the time. Using the mean wah responses at **other houses** exposed
to the same stimulus in the same modality gave 67.4%. This suggests
treatment averages can carry information shared with behaviour,
even when larger local changes do not track how soon the birds
return.

## Reproduce

Use 0371's local inputs, including the table of feeding latency.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0372-wait-to-feed
"$p" -m pytest -q "$d"
"$p" "$d/run.py"
```

**What changed.** Keep the raptor comparison as an experimentally
anchored context result. There is no basis here for converting the
wah total into a feeding delay or saying that the call instructs
listeners to wait.
