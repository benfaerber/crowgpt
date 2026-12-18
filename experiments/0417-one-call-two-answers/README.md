# 0417 · One call, two answers

**60.0% correct** for assigning two replies to two known
listeners given just their delays to one opening. Most of the
evidence for who is listening accumulates across many openings.
The tiny check where **both** birds heard a playback had 49.3%
event-weighted accuracy and provides no such confirmation.

[Plan](PLAN.md) · [Results with every comparison](results.json)
· [Full profiles](../0416-listener-controls/) · [Reference dates](../0415-which-bird-is-listening/)

## A trial the algorithm can see

A live caller began after two seconds of quiet. One bird answered
then. Another answered the recorded opening in a passive playback.
The two answer delays are measured from the **local** start in
each recording. There are two possible assignments to the two
listener names. Use their reply histograms from the original 26
reference sessions. Add a half count per bin before smoothing.
Assign whichever way gives the higher product of the two
probabilities. The rule doesn't get to know which delay came from
which setting. It gets two candidate names and both delays.

Of **807** linked openings, there were **414** outright successes,
**286** errors and **107** ties. Half credit on ties gives 57.9%
if each event counts equally. The planned unit was a comparison
of two listeners on a given sequence. Ten of 13 comparisons beat
half, one tied, two fell short. Giving these 13 equal weight gives
**60.0%**. Guessing the earlier response came from the bird with
the earlier reference median gave 55.4%. With just one response
and equal prior odds of the two names, accuracy was 57.6%.

## Keep repeated listeners together

In the 13 comparisons there are 14 listeners and seven original
sessions. Five birds only appeared as original listeners, six only
in replay and three in both. Reassign each bird's old reference
as a unit, within these three sets, in all 518,400 possible ways.
Preserve the full set of trials, roles, number of appearances
and candidate pairs. The reference reassignment is the sole
randomization. It assumes exchangeability within these sets.

| Task | Observed | Mean reassigned | As good or better | Upper-tail fraction |
|---|---:|---:|---:|---:|
| **Assign both replies to one call** | 60.0% | 51.6% | 8,158 | .01574 |
| One reply considered alone | 57.6% | 51.0% | 10,630 | .02051 |
| Assign profiles from all shared openings¹ | 13/13 | 55.1% | 196 | .00038 |
| Assign profiles using joint answers only¹ | 12/13 | 55.7% | 4,930 | .00951 |

¹ The assignment of profiles was known when the shuffle was
designed. These two rows are post hoc checks. The chosen tests
also follow related work on the same data. The first row was
specified before measuring the one-call result. Its planned
criterion passed. Reassigning across roles as well gave p = .00744
in 99,999 draws with one added. None of these fractions measures
how often a result like this would arise across all the research
questions considered in this project.

## Sensitivity of the one-call result

| Change | Joint openings | Mean across comparisons |
|---|---:|---:|
| Only 20 ms alignments | 725 | 59.9% |
| No possible replay of original reply within 100 ms | 428 | 62.9% |
| Both restrictions | 381 | 62.1% |
| 25 ms bins | 807 | 58.8% |
| 100 ms bins | 807 | 60.3% |

Leaving out one listener gives 56.6–62.1% and leaving out one
original session gives 58.3–62.3%. The first largest subset with
no reused listener or source recording gives 59.2% across six
comparisons. Enrollment sessions can still connect these birds.

There were two comparisons with two different **playback**
listeners to the same sequence. Accuracy was 49.7% on 148
openings and 40% on five. That is 44.8% weighting the two
comparisons equally. Live and passive responses can differ
systematically. Even an effect under a role-preserving shuffle
may depend on recording, age, selection or the speaker's earlier
interaction with the original listener.

Run `run.py` after 0416. Tests check exact enumeration on a small
problem, every placement of known probability pairs, ties, event
boundaries, disjoint sets and agreement with the earlier profile
calculation.

**What changed.** A single reply gives a modest clue at best.
Retain the identity-level randomization and use more than two
comparisons to test listeners in the same playback condition.
