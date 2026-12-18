# 0383 · Rumble duration and the recipient's age

**No reliable age effect in other callers.** For recipients born at
least six years apart, 24 callers favored the younger recipient
in **63.9%** of comparisons after matching the broad context. The
interval included half, and with recipients of the same sex the
estimate fell to **44.0%**.

[Plan](PLAN.md) · [Results](results.json) ·
[The five quartets that prompted this check](../0382-two-callers-two-listeners/README.md)

## Separate the follow-up from the observation

Of 437 high-certainty observations, 40 calls from 11 callers were
used in the acoustic comparisons in 0382. Removing every call by
those individuals left 335 observations. These contain 49 eligible
listener pairs within 28 combinations of caller and context,
from nine caller groups. Counts differ from a check using recipient
age at call time. We used the gap between birth dates as specified,
recovering one consistent birth date for each recipient from the
recording date and estimated age.

Take medians per recording date within caller, behavior and
recipient. For each recipient pair compare all combinations of daily
medians, counting equal lengths as half. Average over pairs within
context, then contexts per caller, then callers. Fifteen callers
favored the younger recipient, one tied and eight favored the older
one. The mean log duration ratio was only +.036, corresponding to
a geometric mean difference of about 3.6%.

Resampling callers 20,000 times gave a 95% interval of 46.9–80.2%.
Resampling the nine caller groups gave 45.8–88.0%. Permuting entire
recipient histories within caller and context gave p = .0642 in
19,999 draws. Those histories need not be exchangeable. Age is
associated with other factors, including sex. Of the 87 observations
with male recipients, 81 involved a juvenile. The corresponding
count for female recipients was 46 of 248.

| Eligibility | Callers | Pairs | Younger gets longer |
|---|---:|---:|---:|
| Main comparison | 24 | 49 | 63.9% |
| Greeting only | 19 | 32 | 59.6% |
| Contact only | 8 | 16 | 68.8% |
| Care only | 1 | 1 | 100% |
| Same sex | 18 | 27 | 44.0% |
| Same date | 9 | 9 | 66.7% |
| Two adults | 13 | 18 | 62.8% |
| Remove discovery dates and recipients too | 15 | 30 | 51.7% |
| Any nonzero birth gap | 28 | 65 | 69.1% |

## Reproduce

Use the local inputs for 0382.

```sh
d=experiments/0383-rumbles-and-age
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
```

## What changed

Treat the perfect agreement on relative duration in 0382 as a clue
for a future matched experiment. Neither a general age effect nor a
shared individual label follows from these results. In particular,
the data cannot separate age and sex cleanly.
