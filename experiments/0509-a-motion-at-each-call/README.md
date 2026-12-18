# 0509 · A movement at each call?

**The three axes together failed.** Discarding their directions
uncovered a short, repeatable rise in motion around the marked
starts of calls in one hour on a wild carrion crow. This was a
secondary result. There is no speaker ID or evidence here about
a call's meaning.

[Plan](PLAN.md) · [Results including each omission](results.json)
· [Matching these clocks](../0508-a-crow-on-two-clocks/README.md)

## What was compared

On the sole paired recording from 0508 take all 100 probable
adult call marks. Separate bouts when consecutive onsets are
more than 20 s apart. This gives ten groups of 23, 3, 7, 2,
31, 16, 2, 3, 7 and 6 calls.

For each event center the acceleration per axis within a
−300 to +500 ms window and normalize the whole vector to
unit length. Repeat at 80 nearby displacements at 100 ms
intervals from −4 to +4 s. Average within each group, then
subtract its mean across all 81 shifts. Every bout matters
equally. A repeatable event has a large **mean dot product**
over all 45 pairs of bouts at the true alignment.

Independently select one displacement for each bout, keeping
its internal timing. Recompute the entire dot product score
99,999 times. Tail counts include the observed data. These
are diagnostics under approximate local stationarity, with
dependence across close displacements and one individual.
For the ranks, use the other groups at their true offsets to
score the remaining group and report the fraction of its
80 alternatives beaten, half credit for ties.

| Features | Dot product | Tail / 100,000 | Mean rank | Above half |
|---|---:|---:|---:|---:|
| Three axes | +.0001 | 45,445 | 54% | 6/10 |
| 40 ms earlier | +.0005 | 42,810 | 56% | 6/10 |
| 40 ms later | +.0014 | 37,827 | 57% | 6/10 |
| Before only | −.0006 | 48,059 | 62% | 6/10 |
| After only | −.0048 | 67,013 | 43% | 4/10 |
| **Movement magnitude** | **+.0442** | **21** | **74%** | **8/10** |
| Magnitude at ends | −.0065 | 78,980 | 44% | 4/10 |
| Magnitude at uncertain marks | −.0141 | 59,284 | 43% | 2/4 |

## What repeats

Use the magnitude after filtering each axis above 1 Hz, as
in 0508. The group ranks in order were 78%, 100%, 100%, 14%,
95%, 100%, 65%, 99%, 65% and 29%. Omitting any one bout
left positive similarity and a tail of at most 2,711. The
median magnitude across calls was .070 g at −100 ms, .119 g
at the mark, .132 g at +80 ms and .064 g at +380 ms.
The filter uses both directions of time. The apparent
lead could reflect filtering and clock error.

These further checks are exploratory. Joining bouts within
a minute gives six groups with ranks 81%, 99%, 100%, 99%,
83% and 85% (tail 2). Excluding two calls marked in flight
gives 78% mean rank, eight of nine above half (tail 22).
At **individual** marks the mean rank is just **64%**
(66% weighting groups equally). For sound power at 700–3,200
Hz it is 60% in the quieter half and 67% in the louder
half. Splitting at each bout's median gives 65% below
(n=47) and 63% at or above (n=53). Rank correlation with
20–200 Hz power was .015. Multiple checks share the same
data and the tails are unadjusted.

Run `python run.py` after 0508 with the same environment.
The analysis uses raw accelerometry. Sound determined the
clock match and the call labels. Movement noise, shared
activity, calling by the wearer and movement in response to
a different caller remain possible.

**What changed.** Drop direction as a general detector here.
Test the brief change in magnitude against variation in
duration *within* bouts. Do not assign speakers from this.
