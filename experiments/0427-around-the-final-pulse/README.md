# 0427 · A higher raw reply rate disappears beside the parent's own timing

When the young marmoset waited **2–5 seconds** after a parent
finished, that parent started again within five seconds of the
youngster's **end** in 31.11% of cases. During interruptions this
was only 6.06%. Almost the same difference appeared at comparable
points in the parent's other calls, reaching 30.70% and 4.67%.
The planned extra increase for later calls failed.

[Plan](PLAN.md) · [Scores](results.json) · [Control separation](../0426-when-the-control-hears-the-case/)

## Keep track of how long the parent has been quiet

Take just the first start from the youngster after an adult begins
a call, provided no one else has started since. Require the same
clean openings and time margins as 0425. Match to another adult
call 20–300 s away in the **same recording**, with the same number
of pulses and total duration within 300 ms. Transfer both endpoints
relative to the adult's final end. Require no youngster or further
adult start yet at the placed onset. All later activity is allowed.
Average controls per case and cases per youngster, then weight the
twins equally and average the five cohorts.

| Youngster starts | Cases | Pairings | Adult return within 5 s of youngster end | Control | Difference |
|---|---:|---:|---:|---:|---:|
| During parent | 821 | 10,093 | 6.06% | 4.67% | +1.39 pp |
| 0–2 s later | 3,747 | 48,725 | 22.75% | 21.76% | +0.99 pp |
| **2–5 s later** | **4,029** | **44,644** | **31.11%** | **30.70%** | **+0.41 pp** |

The difference of the last and first excesses was −0.98 points,
with two of five cohorts above zero (sign-flip upper tail .625).
Matching recent activity of both animals gave +0.22, code 1 gave
−1.52, later columns gave −1.47, and the two adult rows separately
gave −0.87 and −2.12. Those rows had 15,267 and 7,436 original
adult starts before filters, matching the published totals for
mothers and fathers respectively. We retain local row identities.
Requiring no youngster for one more second past the placed onset
gave −1.15. Requiring quiet through the whole adult call recovers
the 815 cases and +0.82 point ten-second result in 0426.

## A clue in the first seconds

Begin the clock at the youngster's **start** for the 2–5 s group.
Adult starts are now **lower** in the real exchanges.

| Period | Real | Control | Difference |
|---|---:|---:|---:|
| While youngster calls | 1.10% | 4.61% | −3.52 pp |
| First 5 s from onset | 17.25% | 23.72% | −6.47 pp |
| First 10 s from onset | 51.43% | 52.25% | −0.82 pp |

All five cohorts gave fewer starts in the first five seconds
from onset. The direction and clock were among several comparisons.
Response rates by five seconds after the youngster ends are similar,
but using that clock drops every start during its call. Counting
only starts before another youngster call gives a higher apparent
return in real exchanges (30.32% vs 17.77%). After a real call the
youngster may pause. In a control it can call before the placed
end. This competing event changes what is being counted.

## The boundary itself is inconclusive

| Half-width | Eligible before / after | Matched before / after | 5 s after youngster end, before / after | 10 s from adult end, before / after |
|---|---:|---:|---:|---:|
| 250 ms | 68 / 68 | 67 / 62 | 11.1 / 12.0% | 25.9 / 35.0% |
| 500 ms | 152 / 233 | 146 / 215 | 7.6 / 16.6% | 24.5 / 38.9% |
| 1,000 ms | 383 / 1,778 | 362 / 1,672 | 10.6 / 18.3% | 27.7 / 36.2% |

Starts become much more frequent after the parent finishes.
At 500 ms the two-pulse share is 74% before vs 59% after,
the average age column 3.69 vs 4.26 and the prior 30 s adult
count 0.88 vs 1.19. The real and hypothetical ten-second clocks
have different histories. The sparse observations closest to the
boundary do not establish a discontinuity. Matching documented
calls could condition on an effect of the interruption itself.
Later controls can include actual calls. None of these estimates
establishes whether a parent means to give feedback.

Run `run.py` after 0426. Tests cover onset ties, strict
follow-up, interval assignment, other intervening calls and
missing cohorts. [Results](results.json) include history and
duration for the boundary groups before and after selection.

**What changed.** A high absolute reply rate after waiting is
insufficient. Test for a temporary delay across recordings from
other groups, keeping the youngster's onset fixed.
