# 0342 · Apply the same clock to individual microphones

**The top timing match was the recorded mate for all eight zebra
finches across four sessions. On day one, only one of eight.** This
is a positive control in a species already known to coordinate calls
with partners. It does not replicate the rook study in another colony.

[Plan](PLAN.md) · [Results](results.json) · [Rook rules](../0340-social-timing/README.md)

## What transferred

One flock with four females and four males, individually recorded.
The study's channel key and interaction table agree on caller and
pair assignments. We use 33,833 call starts and no sound or call types.
There are no duplicate caller-time rows within a session. The duration
column is a placeholder. Usable calls per bird varied from 14 to 3,816
inside a session. Session numbers follow the original day key.

For each sex-matched score, compare the recorded mate to each of the
three alternatives of the same sex. The last column instead asks
for a single first choice among all seven alternatives.

| Day | Calls | Within 1 s | 2–12 s | Ratio | Adjust for 5 s blocks | First among all from 1 s |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 6,830 | 75.0% | 75.0% | 50.0% | 50.0% | 1/8 |
| 7 | 13,144 | 100% | 100% | 100% | 100% | 8/8 |
| 11 | 9,530 | 91.7% | 75.0% | 100% | 79.2% | 6/8 |
| 18 | 4,329 | 95.8% | 62.5% | 100% | 100% | 7/8 |
| Later days pooled | 27,003 | 100% | 100% | 100% | 100% | 8/8 |
| All | 33,833 | 100% | 100% | 100% | 100% | 8/8 |

Only the documented assignment among all 24 possible one-to-one
matches scored as high on the primary pooled test (p = 1/24).
The alternatives aren't additional flocks. We have repeated
observations of the same birds. Excluding lags below 100 ms retained
the pooled result. Longer lags alone were enough here. Timing
within [five-second blocks](../0341-within-five-seconds/README.md)
worked on later days. Pairing was still developing early. Day-one
comparisons use retrospective partner labels and the recording does
not establish when a pair formed.

## A different measurement on the other groups

The original 22,700 interaction summaries include three trials.
As a descriptive check pool the signed published correlation values
across call types, days and directions. In I, II and III the
same-sex comparisons gave 66.7%, 100% and 83.3%. The top match
across everyone was a partner for 1/4, 8/8 and 5/8 paired focal birds.
Trial II is the same group as above. This is neither a timing rerun
nor a sample of three independent successes. The summary has already
undergone the authors' analysis and thresholding.

## Reproduce

Use the local files described in the [source note](../../data/experiments/0342-other-flocks/ORIGIN.md).
Run `pipelines/representation/.venv-birdnet/bin/python experiments/0342-other-flocks/run.py`.
The program checks all hashes, group sizes, membership, units and
chance means across all assignments before reporting ranks.

**What changed.** An individually recorded flock is a useful positive
control. Keep the early day and the two less successful groups in
view. The pooled number alone overstates what to expect on a new day.
