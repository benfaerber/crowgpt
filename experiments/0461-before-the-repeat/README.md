# 0461 · Before the repeat

**The earlier flight identified the aerial alarm over a seet
in 16 birds, with four losses and four ties.** The rule
watched until 500 ms after playback started. The gap between
the two copies of the element was itself 500 ms, so the
second copy could not yet have been heard.

[Plan](PLAN.md) · [Deadline scores and 24 pairs of trials](results.json)
· [Does the repeat move later flights?](../0462-when-the-note-returns/)

## The first part of the recording

The authors established a difference in average response
timing between the call types. In this reanalysis, compare
the two trials of the same wild adult fairy-wren at the same
gap. The earlier recorded start of flight wins. One start
beats none and two missing starts or simultaneous starts
tie. Ignore outcomes after the deadline. Ties split. Weight
birds equally in each territory and then average over 17
territories. This gave **76.5%** at the planned deadline,
above the 70% target. Flipping all signs in a territory
together, 1,472 of 131,072 assignments reached that score
(one-sided .0112). This reference assumes exchangeability.
It does not account separately for reuse of tracks or the
balanced playback order.

| Deadline | Aerial flights / 24 | Seet flights / 24 | Wins | Losses | Ties | Equal territory |
|---|---:|---:|---:|---:|---:|---:|
| 60 ms | 4 | 0 | 4 | 0 | 20 | 57.4% |
| 100 ms | 14 | 4 | 13 | 1 | 10 | 73.5% |
| 140 ms | 18 | 5 | 16 | 1 | 7 | 80.9% |
| 250 ms | 18 | 10 | 16 | 3 | 5 | 77.9% |
| **500 ms** | **18** | **11** | **16** | **4** | **4** | **76.5%** |

250 ms is the planned secondary summary. The other early
deadlines illustrate the time course, selected after looking.
The 50 fps video makes 20 ms the smallest step. Later frames
may have been needed to classify a movement as flight. The
observations are retrospective and give no perceptual limit.

## Could something else give it away?

* **Only whether any flight occurred by 500 ms.** Ten wins,
  three losses, 11 ties, or 66.2%. With eventual flight in
  both trials, eight wins out of ten with one tie. The first
  *reaction* instead of flight gave 18 wins and one tie in
  24. The eventual ordinal response favored aerial 16 times
  with five ties. No flights were recorded for 24 parrot
  control trials.
* **Recording position.** Aerial came first in 12 pairs
  and won nine, later in 12 and won seven. Distance to the
  loudspeaker alone gave 47.1%. Giving one frame tolerance
  for ties gave 79.4%. Subtracting rough acoustic travel
  times gave 75.0%. Across all 120 playbacks seven first
  reactions nominally precede sound arrival, including
  four long-gap trials. This flags uncertainty in timing
  and possible pre-existing movements. Excluding those
  pairs and two birds with date and order discrepancies
  left 14 wins, one loss and three ties.
* **Reuse.** The 16 sources per type each served one or two
  listeners. Removing one track at a time gave 73.3–81.3%.
  In focal-number order, retaining the first disjoint pairs
  of source tracks left 16 decisions with ten wins, three
  losses and three ties (71.9%). Reversing that selection
  gave 11 decisions and 70.0%. A single name spelling had
  two capitalizations but the same focal number.
* **Shorter gap.** At 50 ms between copies, the decision
  by 500 ms gave 18 wins, four losses and two ties, with
  22 flights to aerial and 17 to seet. Now the second
  element could also contribute. Relative response speeds
  across birds were weakly consistent between intervals.
  For first reactions, the same ordering occurred in 55.3%
  and 55.6% of bird pairs for aerial and seet. For time to
  fly among birds flying to both, 54.4% and 67.4%.

The examples in the results give initial movement time,
flight time, ordinal reaction and order for long-gap aerial,
long-gap seet, then both short-gap trials. Times are in ms
with missing values left empty in the sense of JSON nulls.
See [0460](../0460-before-the-alarm/) for response codes.
For 16 of 120 playbacks the authors used field judgments of
destination. All 73 flights match the yes/no field score.

Run `python run.py` with the same archive as 0460.

**What changed.** Score time to flight against a deadline
when testing whether a bird used the first note. The
classification is already informative before a repeat.
The timing of later departures may carry separate information.
