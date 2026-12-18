# 0410 · How long do we need to listen?

A conservative timing rule flagged both directions in **39/40**
live zebra finch sessions. It flagged only the bird in **40/45**
passive playback sessions, with neither side flagged in the
remaining five. No passive recording passed as a responder.
Neither direction passed in any of 14 mismatched live pairs.
These are long sessions, typically about a day of observations.

[Plan](PLAN.md) · [Results](results.json) ·
[Original rule](../0397-which-side-listens/) · [Channel controls](../0400-which-way/)

## A flag for each direction

After a call by A with two seconds of joint quiet, score a first
start by B 100–800 ms later. Subtract B's rate at matched quiet
times nearby. Then exchange A and B. The earlier rule always
picked a direction if it could compare the two scores. This
additional diagnostic can flag either, both or neither.

To flag a direction, require at least 25 starts with matches spread
over at least eight five-minute blocks. For every occupied block
recompute the mean after leaving out that block's contributions,
keeping the original matched controls. Form a standard jackknife
error from the variability of those means. Require the mean minus
the 97.5th percentile of Student t times that error to exceed zero.
Use the number of occupied blocks minus one degrees of freedom.

| Setting | Sessions | Median hours | Both | Just one | Neither |
|---|---:|---:|---:|---:|---:|
| Later live pairs | 14 | 26.1 | 13 | 1 | 0 |
| Earlier live pairs | 26 | 18.1 | 26 | 0 | 0 |
| Natural sequence replay | 15 | 26.7 | 0 | 13 | 2 |
| Fixed intervals | 14 | 24.8 | 0 | 12 | 2 |
| Random intervals | 16 | 24.8 | 0 | 15 | 1 |
| Channels from different pairs | 14 | 26.0 | 0 | 0 | 14 |
| Responsive model | 8 | 26.4 | 7 | 1 | 0 |
| Responsive timing, random sounds | 11 | 26.2 | 6 | 5 | 0 |

All the [specified checks](PLAN.md) passed. In live session 35,
one side had a positive excess of 3.59 points but a lower limit
of −0.04 points. The two inconclusive natural replays, 3014 and
3024, involved the same subject. The interactive model can also
give two positive responses. This is evidence about contingency
in two streams, with no identification of either as biological.

## If we know one side is a recording

Now force a direction decision whenever there are 25 matched
starts on each side. Compare the larger adjusted reply rate
to a simple choice of whichever side more frequently follows the
other, counting every first reply at 100–800 ms without requiring
silence. Recompute both rules inside separate non-overlapping
windows in each natural replay, starting at the first observed
start of each continuous segment. No borrowing control times or
replies from the next window. The same reply can follow several
starts in the simple count.

| Minutes | Full windows | Eligible | Sessions represented | Adjusted | Simple count |
|---:|---:|---:|---:|---:|---:|
| 1 | 23,594 | 0 | 0 | — | — |
| 5 | 4,701 | 3 | 2 | 100% | 100% |
| 15 | 1,548 | 152 | 14 | 83.9% | 92.1% |
| 30 | 766 | 194 | 15 | 82.3% | 92.6% |
| 60 | 368 | 171 | 15 | **85.7%** | **91.9%** |
| 120 | 172 | 120 | 15 | 85.0% | 93.0% |
| 240 | 79 | 67 | 15 | 88.9% | 94.1% |
| 480 | 25 | 25 | 15 | 96.7% | 93.3% |

Accuracies give ties half credit, then give eligible windows
equal weight within each session and represented sessions equal
weight. All 11 recipients were represented at an hour. With only
one matched start required on each side, 314 hours qualified
and accuracy was 81.9% adjusted and 90.4% by count. On the full
sessions the scores are 15/15 and 14/15, respectively.

Forcing a choice and establishing sustained evidence are very
different. At an hour just 12.7% of all windows met the block
criterion for the listener alone. Whole sessions reuse birds,
acoustic conditions and stimulus sequences. Time windows overlap
across scales. A block interval can be optimistic with correlated
blocks or common causes. It cannot validate an estimate for
another animal or recording setup. The analysis was specified
after the whole-session rates were known.

## Reproduce

Run `run.py` in the 0396 environment after 0397 and 0400.
All 236 whole-session directional estimates are checked against
those reports. Tests check the jackknife by direct deletion,
segment breaks, empty windows and agreement with fitting to
each window separately.

**What changed.** Preserve the option of reporting neither or
both directions and the amount of supporting observation. On
short active excerpts with one known recording, the simpler
count is a strong starting point. A few seconds of field audio
cannot support a sustained response claim using this test.
