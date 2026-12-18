# 0354 · Can a nest call's pace identify its caller on another day?

**No useful signal here.** For 14 wild nesting females, a bird's median
time between call starts on one day was closer to its own on another
day than to a rival's 48.5% of the time. The planned shuffle gave
50.0% on average and p = .561.

[Plan](PLAN.md) · [Results](results.json)

This is a separate collection from [0340](../0340-social-timing/README.md).
The two wild colonies with individual IDs are labelled A and B locally.
Both were observed during nesting. Females are identified by nest
position. An observer tried to follow one identifiable female through
a series. The study selected clean, nonoverlapping examples of the
same call type for acoustic analysis. We used every named entry in
the archived table from those two colonies, before any later cuts by
the authors for their own question.

| Coverage | Wild A | Wild B |
|---|---:|---:|
| Named calls / all labelled calls | 993 / 1,428 | 303 / 341 |
| Distinct names | 44 | 20 |
| Dates | 11 | 2 |
| Eligible intervals / eligible bird-days | 364 / 46 | 96 / 17 |
| Focal birds with repeated dates | 11 | 3 |
| Pairs of dates / directed comparisons to rivals | 18 / 169 | 3 / 45 |
| Correct ordering | 49.5% | 45.0% |

Only **one** combination of two different named birds started within
a second in these 19 recordings. There were 28 at 2–12 seconds. The
study was not sampling the whole colony's calling schedule. Neither
scarcity nor abundance of coordination follows from those numbers.

## How much could we tell from tempo alone?

Keep intervals from 0.35 through 2 seconds between consecutive labels
of the same known bird in a file. Use the median log interval for each
bird-day with at least three. Compare a bird with itself and all
eligible alternatives on the other date. For each pair of dates, average
over rivals in each direction and then over available directions.
Average over date pairs and then focal birds. Every primary comparison
had at least two rivals. Credit a tie as half.

Shuffling entire profiles among eligible birds separately each day
19,999 times retains uneven sampling. Redrawing just focal birds with
replacement gave a descriptive 95% range of 34–64%. Rivals recur,
and only three birds contributed in B. A weak effect could escape
this test.

| Check | Focal birds | Correct ordering |
|---|---:|---:|
| Use a 3 s upper limit | 14 | 47.9% |
| Use a 1.5 s upper limit | 11 | 59.6% |
| Median of log end-to-start gap | 14 | 54.2% |
| Median of log duration | 14 | 47.1% |
| Both birds on both dates | 12 | 51.4% |
| Rival in same nest cluster | 7 | 48.2% |
| At least five intervals | 6 | 47.7% |
| Drop first interval in every run | 6 | 66.2% |
| Mean log interval | 14 | 51.0% |

The last few estimates use changing subsets. Dropping the first interval
improved the number on just six birds, with a 41–92% resampling range.

## Reproduce

With the timing table in the [local data directory](../../data/experiments/0354-rook-timing/ORIGIN.md),
run from the repository root

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0354-rook-timing
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** Don't substitute an individual's typical pace for
its voice. For an independent test of the mate result, look for all
callers recorded together, including both members of each pair.
