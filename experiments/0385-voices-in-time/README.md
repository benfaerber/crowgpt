# 0385 · Can a listener find two named birds without marked calls?

**72 of its 117 top moments had both birds right.** The earlier listener
found 64. That gain concentrates in one colony and drops away as the
search expands. Only **one** of the new listener's 72 correct moments
is a documented partner pair. Using just the easiest clips would miss
a lot of the social behavior we set out to hear.

## Development recordings

[Plan](PLAN.md) fixed before training. All three listeners get continuous
audio and the roster of previously heard birds. Each of 18 dates is
absent from its own training fold. The independent model learned a
20 ms track per name using mixtures from a bank of 6,816 isolated
calls across folds. The natural model also saw some true neighbors.
Neither was trained on group identities. The 0374 comparison uses its
existing assignments, including overlap proposals.

A hit requires the exact unordered names and an earlier onset within
150 ms, after suppressing weaker proposals within 250 ms. There are
1,273 differently named starts within one second of each other plus
498 short two-name marks. The same call can participate in several
pairs. The search keeps the top five candidates per hour, ranked across
each colony's recordings with the count rounded up.

| Listener | A /59 | B /58 | Combined | Of which overlaps | Both names correct on partner pairs / proposed | Pair AP A, B |
|---|---:|---:|---:|---:|---:|---:|
| 0374 | 32 | 32 | 54.7% | 0 | 5/14 | .147, .173 |
| Independent | 43 | 29 | 61.5% | 2 | 1/17 | .079, .138 |
| Natural context | 37 | 33 | 59.8% | 0 | 3/14 | .109, .175 |

The 10,000 paired date resamples put the primary change at +6.8
percentage points (95% interval −14.1 to +19.2). Predictions are fixed
during resampling. The primary listener gets the time right 76 times
and recovers just 4.1% of the 1,771 reference pairs at this budget.
Average precision (AP) accounts for the rest of the search. At 20
proposals per hour the independent listener finds 163 correct versus
204 for 0374. Named single-start AP also drops from .458/.515 to
.399/.425. The independent model misses the improvement criterion.

## Additional recordings

On [the extra dates](additional.json), 0374 got 21/88, independent
tracks 19/88 and natural context 20/88. The independent result,
−2.3 percentage points relative to 0374, had a paired date interval
of −31.6 to +6.2. Two of 12 partner guesses were confirmed.
Development's apparent gain did not repeat. Keep the full-stream
denominator, including the [unreviewed time](../0358-unheard-dates/)
where the reference cannot establish success or failure.

## Reproduction

After 0374, run `voice_tracks.py` with CPU PyTorch, then `run.py`
with NumPy and SciPy in the same environment as 0374. The first script
caches eight fitted networks with checks on code and training lists.
Run both again with `--additional` after 0358 and 0374 have processed
the extra dates. [Results](results.json) include the other budgets,
timing, grouping, date variation and single-name checks.

**What changed.** Keep 0374 as the baseline. Evaluate these tracks
as a second opinion in [0386](../0386-blind-links/) and check real
events separately from inferred relationships.
