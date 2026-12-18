# 0423 · A second pulse and a later start

Young marmosets started within 1.5 s of the end of a parent's
first pulse in **11.48%** of matched cases when that ended
the call and **4.36%** when a second pulse followed. By seven
seconds the rates were within **1.04 points**. These records
are consistent with waiting for the parent to finish.

[Plan](PLAN.md) · [Measurements](results.json) · [Family records](../0421-twins/)

## Match the same adult with the same youngster

For each valid two-pulse call seek a one-pulse call within five
minutes in the same recording, with first pulse length within
100 ms. Take the closest in time. The median match was 55 s
away and differed in initial duration by 48 ms. Require quiet
from the youngster during the first pulse. Then time its first
start from the end of that pulse, retaining cases with no
response. Keep seven seconds of follow-up. A misplaced or
ambiguous start in the scoring window cannot serve as an answer.

| Time after the first pulse | Adult stops | Adult continues | Change |
|---|---:|---:|---:|
| 0.2 s | 0.35% | 0.16% | −0.19 pp |
| **1.5 s** | **11.48%** | **4.36%** | **−7.12 pp** |
| 3 s | 24.93% | 22.17% | −2.77 pp |
| 5 s | 41.80% | 39.40% | −2.40 pp |
| 7 s | 50.33% | 49.29% | −1.04 pp |

There were 7,775 comparisons from 300 recordings. First pulses
averaged 1.36 and 1.35 s respectively, with another 1.28 s until
the two-pulse call ended. Wait time capped at seven seconds
increased by 221 ms. In 3.15% of two-pulse cases the young animal
began before the final end. In 17.71% the first start was within
the next 1.5 s **after** that end. This latter interval is later
on the first-pulse clock. The two probabilities measure different
parts of the response.

## How broad is the difference?

All five cohorts had fewer quick starts, by 1.81, 21.12, 2.79,
4.39 and 5.51 points. Give each youngster equal weight, average
the twins, then average cohorts. One of 32 sign assignments of
the five differences is as low as observed. The five sets of
twins share only two parental pairs. The 2,843 one-pulse controls
are often used more than once.

Using each comparison call at most once leaves 4,088 matches and
a difference of −7.81 points. The difference is −7.00 at 50 ms
duration tolerance, −7.05 at 200 ms, −6.85 for code 1 only,
and −4.78 in the later columns. The main criterion passed.
A second pulse is only known after the first. The parent might
stop early if interrupted. Differences in the opening sound,
the current exchange or detectability during overlap may matter.

Run `run.py` after 0421. Tests check early entries, right limits,
no reply, repeat controls and duration tolerance.

**What changed.** Preserve both the first and the final pulse
clocks. A difference in early starts did not translate into a
similar difference in whether the youngster called at all.
