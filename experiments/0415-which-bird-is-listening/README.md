# 0415 · Which bird is listening?

The timing of replies in older live conversations helps rank
individual zebra finches in later playbacks. Across 45 passive
playbacks of three kinds, the true listener beat **70.6% of
20 alternatives** on average. It ranked first in only **9/45**
recordings. These are different measures of success.

[Plan](PLAN.md) · [Ranks and controls](results.json) · [Timing rule](../0397-which-side-listens/) · [Previous state](../0414-already-calling/)

## A reference from the first 26 live sessions

All 21 birds took part before the first playback session. For
each bird, pool delays to its first start after the other bird
opens following two seconds of quiet. Keep 100–800 ms, use
14 equal bins and smooth adjacent counts with weights 1, 2, 1,
reflecting at the ends. Divide by the total. Reference profiles
have 603–7,895 replies each. In a new recording take the delay
profile of the **known listener side** and rank references by
Euclidean distance between square roots of the proportions.

No acoustic, partner or rate features enter the distance. It
needs reliable detection and attribution of starts to the two
sides. The query sessions have at least 19 replies each and none
was dropped. None of the originals of the 15 natural playbacks
was used for enrollment.

## What carries across dates?

| New setting | Birds | Sessions or channels | Beats rivals | First | Top three |
|---|---:|---:|---:|---:|---:|
| **Passive, pooled** | **15** | **45** | **70.6%** | **9** | **18** |
| Fixed | 11 | 14 | 67.0% | 3 | 6 |
| Random | 12 | 16 | 65.6% | 2 | 4 |
| Natural replay | 11 | 15 | 78.9% | 4 | 8 |
| Responsive models | 11 | 19 | 71.6% | 0 | 5 |
| Later live pairs | 15 | 28 | 78.1% | 6 | 11 |

First and top three count recordings or channels. The percentage
first averages over recordings for each bird, then over birds.
For the primary pooled row, 12 of 15 birds beat more than half the
alternatives, the mean rank was 6.87 of 21, and giving the same
weight to each bird gives 12.7% first and 31.8% top three. If only
the 15 represented listeners are eligible, the true one beat
69.8% of rivals. Reassigning the query names jointly, keeping
repeat appearances of each bird together, gives a mean 51.3%
against all 21 and one-sided p = .00072 with 99,999 shuffles and
one added. The [planned criterion](PLAN.md) passed. Reused
listeners and sessions shared by two references limit the null
model. Different rows are related and cannot be counted as
independent replications. This use of the sessions follows other
analyses of these same recordings.

## What else could have worked?

| Reference and query measurement | Beats rivals in passive tests |
|---|---:|
| Reverse direction, other side's delay | 51.0% |
| Fraction of openings followed by this bird | 56.7% |
| Starts per observed hour | 58.0% |
| Time between own successive starts | 58.7% |
| Median reply delay | 63.2% |
| Start at 250 ms | 65.5% |
| Start at 150 ms | 68.4% |
| 100 ms bins | 69.4% |
| 25 ms bins | 70.0% |
| **Planned 50 ms bins** | **70.6%** |
| Drop the quiet requirement | 71.2% |

These are direct alternative rankings. They do not control for
all differences in response rate, room, assigned channel, voice
or partner. The shape can include spontaneous calls and missed
overlaps. The calculation is compatible with reproducible
individual timing, without establishing that another bird uses
it for recognition. The broad timing and playback effects in
these records were studied previously.

## Reproduce

Use `run.py` in the 0396 environment after its verified local
tables are built. Tests compare the isolated responses with the
0397 implementation and check bounds, breaks, smoothing, ties
and equal weights for very different numbers of appearances.
The results use zero-based anonymous listener numbers. There is
no use of rank or outcome to select or trim trials.

**What changed.** Include a bird's own prior reply timing as
a baseline in interaction models. A single typical delay or a
call count misses some of the rank information here. Retain the
full candidate list and report how often the first choice fails.
