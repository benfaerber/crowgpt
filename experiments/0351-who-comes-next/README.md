# 0351 · Which bird will come in next?

A rook that frequently called within a second of the focal bird on
earlier days was a good candidate to call next. **What just happened
in the recording was a stronger clue.** Combining the two improved
the probability estimates of a fitted model. Picking the single best
candidate hardly improved over a simple count of recent calls.

[Plan](PLAN.md) · [Results](results.json) · [Relationship test](../0340-social-timing/README.md)

## The question includes a clue

Someone else is about to call. Which bird will it be? On test dates,
**980 of 10,167** named calls met this condition. The immediately next
annotation had to be another named, non-song caller starting within
0–500 ms after the first one ended. No searching past another sound.
We give the model this condition, the first bird's identity, the roster
of 14 or 6 alternatives and the preceding call log. No inputs from
after the first call, no same-day data in the historical graph, no
social labels, no acoustics. Each bird that figured in a test change
had called on a past date. The labels themselves, including song
classification, were made retrospectively.

| Rank candidates by | A, 813 cases | B, 167 cases | Across 26 dates | Across 980 events |
|---|---:|---:|---:|---:|
| Call count on earlier dates | 7.7% | 29.8% | 16.2% | 15.5% |
| Earlier calls in this file | 17.1% | 31.9% | 22.8% | 24.1% |
| Previous dates' 2–12 s score | 25.0% | 15.9% | 21.5% | 19.1% |
| Previous dates' first second | 32.9% | 23.1% | 29.1% | 26.6% |
| Recent calls, 10 s decay | 43.7% | 44.2% | 43.9% | 47.2% |
| Fitted activity and 2–12 s | 42.2% | 36.8% | 40.1% | 44.8% |
| Fitted plus first second | 44.4% | 44.2% | 44.4% | 47.4% |

The percentage is first-choice accuracy, splitting ties. Columns A
and B average over 16 and 10 dates, respectively. Earlier timing
uses every recorded day before the test date, dropping the very
first date from evaluation. The simple recent rule adds one vote
for each prior call by a candidate in the file, multiplied by
exp(−time since onset in seconds / 10). Permuting bird names on
the historical graph 19,999 times, keeping the same mapping across
days, gave 10.8% on average for the first-second rule and none at
29.1% or higher. In B alone p = .113.

## Does the history add anything?

Train a conditional choice model in the other colony. The baseline
uses recent calls at three time scales, time since last call, file
and historical counts and the 2–12 s graph. Add just the first-second
graph. Redraw whole dates 20,000 times, separately within colony, with
the forecasts fixed. These intervals describe day variation among
the same birds. Days share historical inputs.

| Gain from including past first seconds | Mean | Middle 95% |
|---|---:|---:|
| Bits saved on the true next bird | 0.129 | 0.075 to 0.182 |
| Accuracy vs fitted baseline, percentage points | 4.25 | 1.76 to 7.02 |
| Accuracy vs 10 s decay, percentage points | 0.45 | −2.91 to 3.81 |
| Bits saved on 597 slower changes, over 0.5 through 2 s | 0.025 | −0.007 to 0.058 |
| Quick minus slow gain, paired dates, bits | 0.104 | 0.040 to 0.171 |

The last comparison and the direct comparison to 10 s decay for the
expanded model are follow-ups. Bits saved is the average base-two log
of the probability ratio assigned to the correct bird, 2.743 bits of
loss falling to 2.613 on quick changes. The quick gain was 0.123 in
A and 0.140 in B. It survived dropping changes with preceding overlap
and restricting to the first qualifying change per burst. For the latter,
first-choice accuracy with both inputs fell to 31% in both colonies.
A five-second gap between annotations starts a new burst.

Looking up partners **after scoring**, most of the log gain came
when a partner actually followed (284 events in A, 38 in B). Average
within-date gains were 0.239 and 1.150 bits there, versus 0.012 and
0.017 bits for nonpartners. The small colony has few such changes
and large errors are consequential under log scoring. The earlier-day
graph alone put a mate first for 55.5% and 13.5% of actual mate
switches, respectively. This subset and the quiet-participants
subset depend on knowing who actually followed.

## Reproduce

From the repository root with the 0340 label tables in place, run

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0351-who-comes-next
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

The tests cover future and same-day exclusion, censoring, ties, time
boundaries and date weighting. In each result, the columns of
`by_day` are the case count followed by the keys in `per_day`.

**What changed.** For a ranked forecast, include recent activity and
previous dates' close calling. Keep the 10-second rule as a demanding
first-choice baseline. This test cannot tell when an exchange will
happen or whether the second bird was addressed.
