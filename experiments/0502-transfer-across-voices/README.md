# 0502 · The old rule in a different voice

**Every listener showed the old preference** on calls
whose identifiable speaker × type had never been eligible
for food in that listener's logs. All 12 differences were
positive, from +16.3 to +50.8 percentage points, averaging
**+26.86 points**. This is evidence of transfer across
voices within the task.

[Plan](PLAN.md) · [Results](results.json) ·
[Voice filter](../0501-a-calendar-without-the-voices/) ·
[How matching works](../0499-same-sounds-different-history/)

## One listener at a time

Use the 112 switches between consecutive, undisputed days
in [0471](../0471-yesterdays-rule/). Yesterday's target
and nine other types are all ineligible today. Score
waiting on the old type minus waiting on all nine others.
Only score accepted trials on first presentation of a
filename to the bird. Use zero if one side is missing.
Average switches within bird, then weight birds equally.
Counts below pool trials even in incomplete comparisons.
Consequently their rate difference can exceed the mean
in the last column.

| Selection | Switches with both | Old waits | Other waits | Mean difference |
|---|---:|---:|---:|---:|
| All | 111 | 4,131/4,796 | 23,061/42,282 | +29.67 pp |
| **Voice × type never eligible** | **96** | **1,024/1,205** | **5,781/10,788** | **+26.86 pp** |
| Same, first 50 starts | 40 | 69/72 | 454/718 | +12.50 pp |
| Same, first 200 starts | 82 | 300/327 | 1,709/2,833 | +24.66 pp |
| Same, before first food today | 15 | 20/20 | 127/224 | +6.31 pp |
| Same, also omit abbreviated eligible types | 76 | 806/946 | 4,162/7,894 | +20.91 pp |
| No opening anywhere eligible¹ | 98 | 1,079/1,266 | 6,015/11,185 | +29.13 pp |
| No component anywhere eligible¹ | 93 | 925/1,091 | 5,082/9,510 | +27.46 pp |
| First identifiable voice × type | 19 | 38/46 | 240/404 | +3.95 pp |
| First identifiable opening¹ | 38 | 161/195 | 835/1,571 | +10.27 pp |
| No previously logged components¹ | 20 | 42/52 | 256/437 | +3.95 pp |

¹ Separate restrictions from the full sample. Use named
speakers and complete lists. Drop speaker × types with
incomplete lists in the relevant history. First appearances
check prior starts irrespective of reward, including the
possibility that the opening occurred later in a sequence.
See [0500](../0500-whats-in-a-filename/) for the strengths
and limits of these inferences.

The primary restriction uses known speakers and checks
*all* identifiable eligible starts including future
trials, rejected trials and earlier training. The less
restrictive possibility that a different call from that
speaker earned food is allowed. Reassign yesterday's target
among switches with the same current goal 99,999 times.
None matched the primary difference, or the **48.2%**
score on identifying the previous target by the highest
smoothed wait rate of the ten candidates (shuffle average
14.2%, ties fractional). This clears the planned thresholds.
On the 91 switches with a known next task, replacing
yesterday's category with the *next* one instead gave
−10.72 points, with no listener positive. The other nine
now include yesterday's type.

## Same task and common material

Pair listeners on today's task with different previous
tasks. For **each** previous category require at least
one common stimulus key. Compare how strongly each bird
prefers its own previous category to the other bird's,
then average those two contrasts. Compare means within
each key, then average keys within category. Score the
assignment of previous targets as correct if the joint
contrast is positive. These comparisons reuse trials and
listeners extensively.

| Common key and restriction | Keys counted | Right | Tied | Wrong | Difference |
|---|---:|---:|---:|---:|---:|
| Filename | 488 | 14 | 0 | 1 | +37.5 pp |
| Filename, voice × type filter | 22 | 4 | 0 | 0 | +38.3 pp |
| Inferred opener | 5,686 | 361 | 19 | 31 | +30.6 pp |
| Opener, voice × type filter | 117 | 18 | 4 | 6 | +21.1 pp |
| Same, different boxes | 93 | 13 | 3 | 6 | +18.0 pp |
| Same filter, earliest per opener in session | 117 | 17 | 8 | 3 | +21.0 pp |
| Opener, also omit abbreviated eligible types | 20 | 4 | 1 | 1 | +20.1 pp |
| Opener, no opening anywhere eligible | 185 | 24 | 8 | 7 | +15.4 pp |
| Opener, no component anywhere eligible | 103 | 14 | 5 | 5 | +15.8 pp |

For the filtered 28 opener comparisons (12 birds, eight
targets), 141 of 100,000 assignments including the observed
one equalled or exceeded the difference, and 860 the
assignment score. Recompute eligibility of comparisons
after each shuffle. Schedules can be constrained, so these
are sensitivity checks under exchangeability assumptions.

An opening match allows the rest of the file to differ.
All subjects also have some abbreviated training names.
Unlabelled training and prior nonrewarded exposures are
among the reasons to avoid claiming a first hearing. The
20/20 count before food came from very sparse coverage.
A clean test needs verified novel exemplars.

Run `python run.py` after 0500 with 0501 available.

**What changed.** Keep the previous task in the behavioral
model even for identifiable voices outside the reward
set. Reserve claims about novelty for directly traceable
stimuli and genuinely new listeners.
