# 0403 · Can the original sound predict a new answer?

The 24-feature acoustic rule chose the answered call **51.8%**
of the time, below the 58% target. Simply choosing the longer
call reached **54.0%** and beat chance on all seven original
sessions. Duration was a specified comparison. Its association
with replies in these birds was already known. This checks how
well that observation travels across presentation conditions.

[Plan](PLAN.md) · [Scores](results.json) · [Matched starts](../0401-replay-clocks/)
· [Two audiences](../0402-same-call/)

## Protect the sound from the answer

Use 126,354 eligible stimuli from 30 sessions with fixed or random
intervals, involving 14 live zebra finches. Estimate an acoustic
direction from the difference in mean feature ranks between
answered and unanswered sounds, within ten-minute blocks. Average
blocks using n1 × n0 / (n1 + n0), then sessions within subject,
then subjects. The largest training contrast is lower spectral
entropy in all folds.

Test on 13 presentations of previously recorded natural sequences
to a different bird. Measure each stimulus in its original session,
and its outcome in the replay. Keep two seconds of prior quiet,
50–200 ms stimuli, 50 ms free of the previous sound and no further
onsets for 250 ms on either recording. Fit each rule excluding
the original two birds and the new listener as live subjects,
leaving 11–13 training subjects. Identities in the playback banks
are incompletely known.

Of 15,283 eligible stimuli, 7,697 fell in ten-minute blocks with
at least one reply and one miss. The 1,262 replies begin 250–800 ms
from the start. Compare all answered calls to all misses within
each such block, half credit for ties. Use the training block
weights, average replays within source, then sources equally.

| Rule | Accuracy | Sources above half | One-sided sign-flip p |
|---|---:|---:|---:|
| Full score | 51.84% | 4/7 | .156 |
| Longer stimulus | 53.98% | 7/7 | .008 |
| Lower entropy | 50.87% | 4/7 | .344 |
| Score without duration | 51.39% | 4/7 | .188 |
| Full score within 20 ms duration bins | 49.93% | 3/7 | .523 |
| Previous eligible call's score on the same day | 47.46% | 2/7 | .914 |

Giving each of nine new listeners equal weight, the full score
gets 53.19% and duration 53.52% (eight of nine positive). With
neither source session nor new listener repeated, duration gets
53.95%. Using two-minute blocks gives 53.80% for the full score.
These checks share animals and events. The p-values are descriptive
across multiple comparisons. Neither the recording setup nor a
listener's state is randomized by this analysis.

Run `run.py` after 0401 with the 0396 Python environment. The
eligible feature ranks use the entire session without outcomes.
This evaluates an offline ordering, with no live inference claim.

**What changed.** Keep duration as a simple comparison before
pursuing richer acoustics. Check whether changing the start of
the reply window changes the apparent duration effect.
