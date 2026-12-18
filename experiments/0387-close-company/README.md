# 0387 · Are the names close in time or competing for the same call?

The time scale matters, especially with marked callers. On development
audio, the partner beat an alternative of the same sex **81.9% of the
time** using separate detections close together, versus 62.4% using
competing names on each single detection. But the 2–12 second clock
also gives 74.5%. The planned difference is uncertain.

[Plan](PLAN.md) · [Results](results.json) · [Error problem](../0386-blind-links/)

## Put the clocks side by side

For each interval take the weighted list of possible voices.
For two lists multiply the weights across all combinations of two
different birds. Sum over all calls at each lag in either direction,
then divide by the geometric mean of the two activity totals. For the
same-sound column use the two weights on *one* interval. That control
can reflect an ambiguous voice, real overlap or local acoustics.

| Input | Same sound | 0.1–1 s | 2–12 s | 12–60 s | 1–5 min |
|---|---:|---:|---:|---:|---:|
| 8,478 marked calls | — | 96.4% | 75.8% | 54.8% | 51.7% |
| 13,103 detected intervals, 0374 | 62.4% | 81.9% | 74.5% | 60.6% | 46.2% |
| 24,682 peak frames, 0385 | 59.7% | 78.1% | 68.8% | 53.3% | 54.4% |

Start separation excludes each lower bound. These are fractions of
same-sex comparisons averaged over rivals, mates, then 16 partnered
birds. Ties get half. When asked for a single winner against *all*
other birds, the short clock gets 13, 5 and 6 correct respectively.
For 0374, the same-sound clock alone gets 4, including two in
the smaller colony where the short clock gets none. Two plausible
names for one detection need not indicate two callers.

## How much does a second buy?

Relative to the better of the same-sound and 2–12 s controls, the
short clock adds 7.4 percentage points (95% date interval −7.7 to
+24.8) for 0374, missing the criterion. For 0385 the secondary
difference is +9.2 (+3.1 to +19.3). Marked callers gain 20.5
(+3.1 to +26.6) over 2–12 s alone. Intervals resample 18 dates
within colonies, holding the fits and identities fixed. These are
the 0356 development dates, a subset of 0340.

Subtracting chance based on the activity in each recording gives
97.9%, 78.9% and 72.4% for the short clock. For 0374 the adjusted
12–60 s clock now scores 76.2%. Local shared activity is still a
possible explanation. Results include the alternate strongest-name
rule and clock concordance among all birds regardless of partner
status.

## Additional recordings

On [the extra dates](additional.json) the short clock scored 83.0%
for marked onsets, 76.2% for 0374 and 79.3% for 0385. The respective
2–12 s scores were 67.0%, 63.4% and 73.1%. The main 0374 gain was
+12.8 points over the better control, with a date interval of
−3.7 to +21.9. The secondary difference for 0385 was +6.3
(+2.6 to +20.3). In B the 0385 short and 2–12 s clocks tied.
Marked onsets in B gave the same 54.2% rank at every scale.
The complete stream includes [unreviewed
time](../0358-unheard-dates/README.md).

Run `run.py` in the 0374 environment after 0385. Pass
`--additional` for the other dates after both inputs are ready.

**What changed.** Keep the same-detection negative control. The
separation in observer times shrinks substantially in audio. Avoid
treating two plausible identities as evidence of a quick answer.
