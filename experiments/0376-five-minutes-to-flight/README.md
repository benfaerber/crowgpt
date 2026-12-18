# 0376 · What happens in the next five minutes?

**Neither sound rule reliably picked the morning with the earlier
departure.** We compared wild jackdaws at the same roost at the same
time relative to sunrise. A higher recent level picked the right
morning in 35.8% of comparisons after balancing mornings and roosts.
A larger recent rise scored 46.2%. There were 39 comparisons from
27 mornings in five roost series.

[Plan](PLAN.md) · [Results](results.json)

## Give the clock an equal vote

Every five minutes relative to sunrise, use the preceding 15 minutes
of the published calling-band power series. Compare a morning with
first group departure 2–6 minutes ahead to one with departure at least
12 minutes away. The level is mean dB/Hz in the last two minutes.
Rise is this mean minus the first ten minutes of the available
15-minute history. No whole-hour normalization, no endpoint slopes
or recording duration in the scores. Each early morning gets one vote
in its series, then each contributing series gets one vote.

| Comparison | Contrasts | Louder | Larger rise |
|---|---:|---:|---:|
| **2–6 min vs ≥12** | 39 | **35.8%** | **46.2%** |
| Add matching on rain status | 17 | 30.0% | 25.8% |
| Require agreement of departure records | 23 | 40.7% | 59.3% |
| 1 min vs ≥7 | 46 | 39.4% | 45.8% |
| 7–11 min vs ≥17 | 39 | 26.4% | 73.7% |
| 12–16 min vs ≥22 | 36 | 20.3% | 44.4% |

For the main test, 15 unweighted wins on level and 19 on rise. The
intervals resampling whole sites were 14.4–58.4% and 17.8–72.9%.
Omitting one site in turn gave 26.4–44.7% and 35.6–57.8%. Only five
independent units are available for sign reversals, giving a minimum
one-sided p of 1/32 before adjusting for two tests. Adjusted p was
1 for both. At 7–11 minutes rise was promising in four sites but only
36.1% in the fifth. The one-sided unadjusted p there was .094.

Median level at 2–6 minutes also gave 35.8%. Higher **earlier** level
during the ten-minute reference window scored only 14.7%. Post hoc
this rose to 32.5% matching rain. Weather, other sound sources,
roost size and recorder placement may influence power. We would need
a new sample to test the opposite direction.

## What if the listener gets only one morning?

Learn thresholds on all other sites. Each eligible five-minute tick
is positive for a first departure 2–6 minutes away, negative at ≥7.
There were 30 positives and 219 negatives. Keep both CR series out
together. These are heavily dependent times within mornings.

| Rule | Correct alerts | False alerts | Missed ticks | Balanced accuracy | First alert on time |
|---|---:|---:|---:|---:|---:|
| Level | 6 | 40 | 24 | 50.9% | 0/30 |
| Rise | 17 | 126 | 13 | 49.6% | 0/30 |
| Clock relative to sunrise | 27 | 48 | 3 | 84.0% | 6/30 |
| No alerts | 0 | 0 | 30 | 50% | 0/30 |

A clock threshold often fired much too soon. The data cover just the
last recorded hour ending at the **largest** departure. Truncation
and time of day make performance on these windows a poor estimate of
accuracy for a whole night. No threshold showed convincing practical
utility.

## Data audit and limits

- There are 30 mornings, six series at five grouped sites, with 3,600
  seconds each. Every series ends at the stated minute of the largest
  departure. The first group left earlier on 11 mornings. One morning
  has 214 missing values. Every affected 15-minute history stays out.
- First declines in the occupancy curves differ from first group
  departures by over a minute on nine mornings, up to 13.5 minutes.
  The definitions may differ. For the agreement row we require no
  reported decline by the prediction tick and agreement within one
  minute on both mornings.
- The study's earlier work addressed a rise over the whole predeparture
  hour and experimental playback. This short forecast at a matched
  clock time is a different question. It does not dispute a role for
  vocal coordination.

**What changed.** A clock baseline and the count of false alerts are
essential for early warnings from sound. A departure-aligned increase
alone can look useful even when it does little to distinguish mornings.

With the local tables in place, run
`pipelines/representation/.venv-birdnet/bin/python experiments/0376-five-minutes-to-flight/run.py`.
Tests cover exact window boundaries, rejecting missing samples, matched
weights and training thresholds away from the test site.
