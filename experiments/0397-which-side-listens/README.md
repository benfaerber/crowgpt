# 0397 · Which side hears the other?

**The time-only rule picked the live zebra finch in all 15
natural-sequence playbacks, covering 11 birds.** On each side,
count replies above a baseline of matched quiet moments. The
recorded side produced almost no excess replies even though the
two rhythms often changed together. With two live birds the
weaker direction also showed excess replies.

[Plan](PLAN.md) · [Results](results.json) · [Independent recount](../0400-which-way/)
· [Symmetric timing test](../0396-live-and-replayed/)

## A two-clock test

Take a start by A after at least two seconds with neither bird
starting a call. Did B's first start follow within **100 to 800 ms**?
Compare that indicator with the fraction at other times in the
same recording where **neither bird had just called** and B had
the same approximate time since its own last start. Move the
comparison time by 3–60 seconds in either direction at half-second
steps. Match the listener's previous wait using boundaries at 2,
3, 4, 6, 8, 12, 20 and 40 s. Require an observed history and future
within a continuous segment. Exclude simultaneous starts. Allow
A to continue speaking. Give each qualifying initiation equal
weight after averaging its controls.

Do the same in reverse. The side that more often starts after the
other, above its own baseline, is the predicted listener. Only
timestamps, session boundaries and two anonymous streams enter
the computation. No training, volume, identity, call type, known
stimulus schedule or labels for which side is real. Everything
uses detector assignments that already distinguish the two streams.

## One side could hear

Among 81,358 eligible initiations in the recorded-sequence sessions,
giving each **subject** equal weight, the living side responded
22.4% of the time versus 7.9% at matched times, for **+14.46
percentage points**. The recording responded 6.84% of the time
versus 6.77%, just **+0.07 points**. Repeated sessions are averaged
within each subject before comparing the two directions.

| Choose the side with more… | Sessions /15 | Subjects /11 |
|---|---:|---:|
| Calls | 7 | 5 |
| Raw reply probability after quiet | 12 | 10 |
| Reply probability above baseline | **15** | **11** |

The exact one-sided sign test at subject level is 1/2,048. Some
subjects heard the same source recordings, and the smallest session
margin was only 0.40 percentage points. A simple count of all
100–800 ms cross-side replies regardless of silence also got 14/15
in [0400](../0400-which-way/). There is little evidence in this
sample to distinguish the two rules.

Using a one-second quiet interval kept 15/15. With four seconds,
14/15. Shifting the reply window to 200–1,000 ms gave 13/15.
The last two each got 10/11 by subject. In the separate passive
conditions the original rule got 13/14 fixed-interval and 15/16
random-interval sessions. These observations reuse living birds.

## Can both sides respond?

Consider the smaller of the two excess reply probabilities. A
large value requires responses **both ways**. Every session in
every condition had ≥25 usable starts in each direction. Each
session weighs equally below. The threshold is descriptive.

| Condition | Sessions | Mean weaker excess | Mean stronger excess | Both over +5 points |
|---|---:|---:|---:|---:|
| Live, later continuously recorded | 14 | +8.78 | +22.59 | 8 |
| Live, earlier with gaps | 26 | +7.69 | +23.31 | 12 |
| Previously recorded sequence | 15 | +0.20 | +11.51 | 0 |
| Fixed intervals | 14 | −0.57 | +6.20 | 0 |
| Random intervals | 16 | −0.56 | +9.39 | 0 |
| Responsive model | 8 | +5.00 | +15.42 | 4 |
| Responsive timing, random calls | 11 | +2.30 | +12.71 | 1 |

For each of the ten subjects in both the later live sessions and
the recorded-sequence condition the weaker excess was higher in
the live condition. Mean difference **+6.46 points**, median +4.12.
With any one subject dropped the mean was +5.24 to +6.87. All
1,024 sign patterns gave upper-tail p = .00098. A maximum set of
six subjects with nonoverlapping live pairs selected by IDs alone
gave +10.77 points, all positive (p = .0156). The comparison across
all 40 live sessions gave +6.87 for eleven subjects. The planned
benchmarks passed. Moving the reply window later reduced the
advantage to +4.86, with nine of ten positive.

These tests measure differences in calling, without randomizing the
actual interactions. The same subjects, sources and physical
recording setup recur. Shared events, side-assignment errors and
unmeasured context could help predict onsets. A responsive model
also produces a two-way signal. This rule does not prove intention
or establish what the participants meant. A five-point cut would
miss half the live sessions.

## Reproduce

After [0396](../0396-live-and-replayed/README.md), run in the same
environment. Each session's two counts, baseline rates and number
of alternatives per initiation are in the results. The date or
session summary is the unit of analysis, never an individual
sampled point.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0397-which-side-listens
"$p" -m pytest -q "$d"
"$p" "$d/run.py"
```

**What changed.** Compare the two response directions against
local quiet times before interpreting synchronized rhythms. Retain
a one-way playback and mismatched channels as distinct controls.
