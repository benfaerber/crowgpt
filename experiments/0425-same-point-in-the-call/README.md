# 0425 · Parents return at similar rates after comparable calls

**31.92%** returned within ten seconds after a young marmoset
interrupted them. In comparable adult calls without an interruption,
the probability at exactly the same point was **32.38%**. The
difference of −0.47 percentage points missed the planned three-point
threshold. Three of five cohorts were below zero. Two were above.

[Plan](PLAN.md) · [Results](results.json) · [Shifted clocks](../0424-after-an-interruption/)

## Compare the same parent with itself

For each interruption find calls by the same parent in the same
recording within five minutes. Match pulse count and total duration
within 300 ms. Require an unambiguous adult call, no youngster
already calling at its onset, no bad intervening mark and full
ten-second follow-up. Keep the first interruption per adult call.
For each uninterrupted match, put both youngster endpoints at the
same offsets from the adult's last pulse as in the real exchange.
The placed onset must still fall inside the parent's call. The
average youngster began 1.269 s before and ended 0.443 s after
the parent's final pulse.

Of 867 eligible interruptions, 819 had matches in 224 recordings.
There were 10,117 comparisons against 5,910 distinct other calls,
with a median of nine controls per interruption. The median duration
mismatch was 81 ms and median separation 139 s. Average controls per
case, then cases per youngster, twins within cohort and five cohorts
equally. Five cohort differences for the main question were −3.50,
+0.87, −2.71, +3.56 and −0.56 points. Fourteen of 32 sign assignments
were at least as low. Only two parental pairs recur across cohorts.

| Where the clock starts | Window | Interrupted | Matched | Difference |
|---|---:|---:|---:|---:|
| Youngster end | 0–5 s | 6.06% | 4.68% | +1.37 pp |
| Youngster end | 5–10 s | 26.46% | 28.36% | −1.90 pp |
| Youngster end | **0–10 s** | **31.92%** | **32.38%** | **−0.47 pp** |
| Youngster end | 0–15 s | 52.18% | 51.68% | +0.49 pp |
| Parent end | 0–10 s | 30.93% | 31.89% | −0.95 pp |
| Parent end | 0–15 s | 51.90% | 51.17% | +0.73 pp |

## What the comparison changes

0424 compared interruptions with ordinary youngster calls and
repeated both after moving the youngsters in time. Here the
comparison is with an adult already in mid-call and **no actual
interruption**. This asks a different question. The youngster could
still call later in that control. Selecting a particular duration or
a second pulse might itself select parents responding in a certain way.

* The adult's preceding 30 s averaged 1.24 vs 1.26 starts, the
  youngster's 2.45 vs 2.62. A youngster had finished within the
  preceding three seconds in only 8.3% of cases vs 28.3% of controls.
  Matching this recent history in three bins leaves a +0.34 point
  difference. Also matching adult counts in three bins leaves
  −1.03 points among 620 cases.
* Tightening to 150 ms or loosening to 600 gives −0.08 or −0.90.
  Requiring quiet only up to the placed onset gives −0.19.
  Transferring offsets from the adult start gives +0.02.
  Columns 5–9 alone give +1.10. Starts at least half a second
  into the call give −2.60. One pulse gives +2.17 and two give
  −2.51. These are overlapping secondary comparisons.
* **The nearest match is different.** Taking only the closest
  adult call gives −6.53 points. Closest without replacement gives
  −4.73. In both, all cohorts are below zero. A nearby control
  preceding a case can count the case itself as its outcome.
  Check how often that choice creates a deficit with invented
  interruptions before interpreting it.

Run `run.py` in the 0424 environment. Tests cover isolation,
timing, prior history, missing matches, reuse and weighting.

**What changed.** Keep the interruption comparison provisional.
The broad matched result offers little evidence of a parent
withholding its next call. It cannot establish an absence of
feedback. Check the dependence on how nearby calls are selected.
