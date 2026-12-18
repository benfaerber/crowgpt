# 0465 · When do the extra birds leave?

**Sixteen of 17 late departures followed long alarms.**
Earlier departures were more evenly split, 16 after long
alarms, 13 after short ones. This observation depends on a
cutoff chosen after seeing the times. A separate test that
holds flight decisions fixed and includes the search for
a cutoff gives weaker evidence for a difference in timing.

[Plan and prior observations](PLAN.md) · [Results](results.json)
· [Predicting the intact calls](../0464-predicting-the-whole-alarm/)

## A difference in the distribution

Each of 24 wild New Holland honeyeaters heard a natural
alarm of each length. At 50 video frames a second the
authors scored immediate flight to cover when the bird's
feet left the perch. They reported a median of 260 ms.
All 46 flights in 96 alarm trials have times.

| Elements in alarm | Stayed | Through 280 ms | After 280 ms |
|---|---:|---:|---:|
| 1 | 16 | 7 | 1 |
| 3 | 18 | 6 | 0 |
| 8 | 11 | 7 | 6 |
| 13 | 5 | 9 | 10 |

Combining the first two and last two rows, there were
18 more flights after the longer alarms, 15 of those
in the later time range. Six birds flew in both an early
and a late trial. Each sex and every trial position had
a greater fraction of late departures on long alarms.
Males gave 0 short versus 10 long, females 1 versus 6
out of 24 trials of each class. The later timing could
reflect the mixture of birds that took off, or differences
in the timing of departures by a particular bird.

## Is there any difference, including in how many fly?

For every division of lengths into a shorter and a longer
set, count the fraction of trials at which the bird took
off **after** each possible frame, including zero. Subtract
short from long. Average within bird then sum within each
playback set. Divide the sum across sets by the square
root of the sum of their squared contrasts. Search the
maximum absolute value over all splits and frames again
for each assignment of signs, swapping the direction for
all comparisons together per set.

The winning contrast was **all departures** after 13 elements
versus the other three lengths, at 14/4,096 sign assignments.
Group instead on the first three characters of the playback
set, a possible source bird. The best contrast was departures
after 220 ms on lengths 8 and 13 versus 1 and 3, with
6/256 assignments at least as strong. These are two-sided
symmetry checks. The different lengths represent different
sounds and assignment to a condition is not an exchange
of signs. Both comparisons include the known effect on the
probability of flight.

Choosing the split and cutoff on the other 11 sets each
time gave seven positive contrasts, one negative and four
ties on the held-out set. The mean difference was 29.2
percentage points. Nine of the 12 choices used **all**
departures at 13 versus the rest. Holding out each source
code gave five positive, two negative and one tie.

First movement, a separate outcome, gave a best contrast
after 100 ms at lengths 8 and 13, 358/4,096 with set
flips. Only one held-out set favored the chosen direction,
one opposed, ten tied. Five missing initial movements were
treated as no timed event, including two trials with flight.
The workbook gives 91 reaction times for natural alarms.
The paper reports 90. We keep all 91 recorded values.

## Does timing add information once we know who flew?

Preserve each listener's four flight decisions. Reassign
departure times only among the trials in which that bird
flew. This leaves 17 birds with at least two times. For each
split and frame the overlap of long-call and late-flight
slots is hypergeometric per bird, conditional on the margins.
Center and scale the total by its analytic expectation and
standard deviation. The code checks these moments against
every possible assignment for each bird. Compare the maximum
absolute value over splits and frames to 99,999 independent
within-bird shuffles plus the observation.

The strongest split, after 180 ms on 8 and 13 versus 1
and 3, scored **15,458/100,000** after accounting for the
search. The selected 280 ms threshold gave 15,695/100,000
even before accounting for selection. The division into
early and late does not have strong independent support.

Only **nine listeners** flew to both a short and a long
call. For each compare all their long-call times against
all their short-call times. A departure came later after
the long call 79.2% of the time, splitting ties and weighting
listeners equally. The two-sided within-bird permutation
tail for this additional rank comparison was .028 before
accounting for choice of split, .084 multiplying by three.
The other two splits scored 72.9% and 57.4%. This tests
ordering without a time threshold. It uses many of the same
observations, and assumes exchangeability of times within
birds despite order and shared stimuli.

Run `python run.py` with 0464's local workbook. The timing
matrices are in frames, zero for no time, columns ordered
by increasing alarm length, two adjacent rows per set.

**What changed.** Record the whole flight distribution and
who stayed. Without individual element times and an independent
test of a fixed prediction, these results cannot locate a
second decision or validate the spacing result in 0462.
