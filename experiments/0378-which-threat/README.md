# 0378 · Which threat drew the chatter?

**More chatter did little to pick the sparrowhawk over a pigeon.**
Including silence, it chose the hawk in 52.9% of comparisons within
year and social category. **Longer individual chatters favored a
ground predator over the hawk** in 73.1% of comparisons with a clear
call available. Only 46 of 94 predator trials allowed that test.

[Plan](PLAN.md) · [Results](results.json) · [Exact recount](audit.json)
· [Steller's jays](../0371-seen-or-heard/README.md)
· [Territorial playback](../0377-magpie-response/README.md)

These wild Eurasian magpie trials used a visible model. The published
study already reports different responses by social setting and threat
and refers to evidence for short chatters in response to hawks. Here
we ask how far the pattern goes toward predicting the presentation
from vocal measurements alone.

## Two comparisons

| Input and decision | Autumn | Summer | Equal seasons | Date interval | Adjusted p |
|---|---:|---:|---:|---:|---:|
| Count, hawk above pigeon | 53.4% | 52.3% | **52.9%** | 37.8–66.9% | .331 |
| Mean clear duration, fox or polecat above hawk | 68.6% | 77.7% | **73.1%** | 54.6–94.4% | .028 |

The first comparison has 92 wins and 100 ties in 267 contrasts from
80 trials. Removing ground-level pigeons gave 49.8%. The jay direction
in 0371 does not generalize reliably here. The species, treatments
and type of call differ. Ground predators compared to a pigeon by
count gave 67.7%, rising to 71.5% for pairs and families.

The second comparison has 75 wins and no ties in 95 contrasts from
46 trials on 31 dates. There was at least one clear single chatter
in 28/51 ground predator trials and 18/43 hawk trials. Sum the
durations of the clear chatters within each trial and divide by
their count. The medians of these trial means were **743 ms** for
ground predators and **472 ms** for hawks. A trial can involve
several individuals. The denominator is a selection of trials where
a duration could be measured.

For each comparison give every eligible social category (single,
pair, family, flock) one vote in its season and split ties evenly.
Only two categories contributed clear-call comparisons in autumn
and four in summer. The summer single category scored 25% on four
comparisons. One ground trial contributed both comparisons in the
summer flock category. The estimate for pairs and families alone
was 86.4% in a follow-up check.

We shuffled treatments 19,999 times within season and category
and adjusted the two tails by Holm. An independent integer recount
grouped all **8,047,226,880** possible label assignments by score,
confirming the duration result (unadjusted p = .01362). These tests
assume exchangeability within those strata. The 95% intervals
resample dates within year 20,000 times, recalculating the means over
comparisons that remain possible. The duration interval uses 19,836
draws retaining both seasons. Requiring every cell left 5,444 draws
and an interval of 58.1–87.5%. Removing one date in turn gave
67.8–81.9%. Unidentified birds and territories may repeat.

## Does duration add information beyond count?

The distinction is unresolved. Count alone on the same 46 trials
gave 70.6%. The difference was +2.5 points (−17.8 to +31.0).
The duration score fell to 67.2% requiring at least two clear calls,
64.3% for 20 comparisons with counts within a factor of two and
69.4% when the ground trial had no more calls than the hawk trial.
A logistic model using count and mean duration trained on the
other season scored 66.8%, against 70.6% using count alone.

**What changed.** It is worth distinguishing the number of calls,
the length of a clear call and whether any bird called at all.
0377 varied playback calls in a territorial setting. Its receiver
responses and the threat presentations here come from different
experiments. They cannot show a listener inferring the predator from
a particular call. A direct test would vary duration and number
independently with the same source birds and measure responses
without a visible threat.

## Reproduce

With the local trial table in place, run

```sh
d=experiments/0378-which-threat
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" "$d/check_duration.py"
"$py" -m pytest -q "$d"
```
