# 0462 · A second wave of takeoffs?

**Some late flights line up with a repeat moved by 450 ms.**
In a wild fairy-wren experiment we noticed three takeoffs at
640, 660 and 680 ms after widely spaced aerial alarms. In
the closely spaced version, three occurred at 180, 240 and
260 ms. Each of those six birds flew early in its other
trial. This is a pattern across listeners. We did not see
an individual repeatedly wait for the second note.

The pattern is **exploratory**. A search including 5,151
possible windows passed two checks on this dataset. Making
predictions for new listeners and sounds proved difficult.
[Plan and prior observations](PLAN.md) · [Results](results.json)
· [Early decisions](../0461-before-the-repeat/)

## An unusually useful manipulation

Each of 24 wild adults heard an aerial alarm and a seet,
each made by duplicating one recorded element with **50 or
500 ms between elements**. Both the source code field and
the track name agree within each pair after accounting for
gap. Presentation order was balanced. We use consolidated
video scoring in 20 ms frames. The study reported little
difference in average time to respond or flee by gap.

A bird might sometimes leave immediately, and at other times
after hearing a repeat. Then only part of the timing
distribution would move. We compare windows shifted by the
known gap difference. Time from first onset **minus gap**
includes the duration of the first element. We cannot turn it
into response latency to the second element without knowing
the specific duration.

## One example, chosen after looking at times

Take the 120–260 ms range after subtracting the gap.
Count each flight inside the window given by its actual
gap, and again inside the other window.

| Playback | 170–310 ms from first onset | 620–760 ms from first onset |
|---|---:|---:|
| Short-gap aerial | 3 | 0 |
| Long-gap aerial | 0 | 3 |
| Short-gap seet | 8 | 0 |
| Long-gap seet | 3 | 1 |

Of the 48 matched comparisons, 15 favored the true interval,
three favored the swap, and **30 tied**. Seventeen listeners
in 15 territories contributed a non-tie. There were 12 wins
and two losses among 31 comparisons with flights on both
trials. The first visible reaction gave four wins, four
losses and 40 ties, so this pattern depends on the
measurement of flight. The five flights beyond 500 ms all
followed the long interval, three to aerial and two to seet.
The seet departures were at 740 and 980 ms. The last one
falls outside these windows.

The excess of correct over swapped window hits is 12.
Shifting both windows 20 ms earlier or later gave 10 and
12. Omitting each source in turn left 10 to 13. It was
six either way round the order of short and long trials.
Dropping the two birds with date and order conflicts left
11. These checks all reuse the same small set of observations.

## Pay for choosing the window

1. Count +1 per flight included with the actual gap only,
   −1 for inclusion with the alternative only. Zero otherwise,
   including no flight. Add the two trials of a pair. For
   each window from 0 to 1,000 ms with both ends on a 10 ms
   grid, test aerial, seet and pooled. Quantization at
   20 ms plus the two gap values gives the 10 ms grid.
2. Sum within territory. Divide the total by the square root
   of the sum of squared territory scores, taking zero when
   all are zero. The best window was **140–310 ms**, pooled,
   with 15 wins, one loss and 32 ties, concentrated in 14
   listeners. The corresponding onset windows are 190–360
   and 640–810 ms. This window is fitted, not a measured
   physiological parameter.
3. Reverse short and long together for all trials in each
   territory. Search all windows and types again on each
   of the 131,072 assignments. **3,389 matched or beat the
   maximum** (one-sided .0259). The raw-sum version gave
   .0158. Standardizing after weighting all territories
   equally gave .0052. The latter variants use their own
   maxima. There is no correction here for every other study,
   outcome or analysis tried in this repository.

The within-territory flips need not preserve counterbalancing.
So we also enumerated the orders conditional on the two
positions occupied by each call type for each bird. Preserve
six occurrences per position for each gap and type, counting
only the four fairy-wren trials. This leaves 247,408 interval
assignments per type. For the descriptive 120–260 ms window
299,951,962 of their 61,210,718,464 combinations scored as
high (.00490, before window selection). In an additional
check repeating the **entire search** on 99,999 uniform
draws from these combinations plus the observed assignment,
3,350/100,000 scored as high on the standardized test.
Neither reference is guaranteed to reproduce the study's
assignment mechanism. They address different dependencies.

## Would this work on a listener we haven't seen?

Choose the interval window on other territories with both
of the listener's tracks also removed. Use both types, the
standardized score and the shortest then earliest window in
a tie. Of 48 comparisons **nine were right, four wrong and
35 uninformative**. That is 55.2% counting a tie as half.
Folds overlap, and looking at the full dataset originally
motivated the procedure. In the experiment with precursor
calls, the gap was always short. The selected 170–310 ms
window contains six flights after the parrot control and
three after the seet. One flight after the control came at
620 ms. There is no second interval condition for replication.

Run `python run.py` in the representation environment. The
paired values give anonymous focal number, type, first
movement times and flight times in short then long order,
zero-based positions among the four calls and the score
in the descriptive window.

**What changed.** Keep the delayed response distribution
when testing repeated calls. The useful independent test
would vary the gap over several values, record both element
onsets, and test for a second concentration of flights that
moves with the repeat while the initial reactions stay put.
