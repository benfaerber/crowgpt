# 0384 · Does the bat addressed more often get the longer sound?

**43.9% giving recipient pairs equal weight, 59.2% pooling
comparisons.** The rule that looked promising in one group in 0380
did not generalize across recipient pairs in two earlier groups.

[Plan](PLAN.md) · [Full results](results.json) ·
[Original observation](../0380-which-listener/README.md)

## Test the direction before looking at duration

The animals were already present and stayed after both encounters.
Count all other eligible interactions in the same treatment, recording
channel and context, excluding the test block of dates, test caller
and both potential recipients as speakers. Assign the longer total
voice time in the first 250 ms to the more frequent recipient.
Ties in voice time or count get half credit.

We found 5,099 eligible records in these two treatments and 222
comparisons using 392 files from 16 callers on 46 dates. We selected
the nearest two encounters with the same caller and different
recipients, within 30 minutes on each day. Test measurements were
matched on treatment, channel and context. The training-period
counts were tied in three tests. There were 130 wins.

Only 16 of 38 recipient pairs scored above half. Ten pairs contributed
one comparison each and one contributed 45. Removing the two adult
males who were addressed so often left 62 comparisons, with a pooled
score of 46.0%. This is a warning about the influence of recipient
composition. Sex is unknown for some bats.

| Conditions | Comparisons | Pairs equal | Pooled |
|---|---:|---:|---:|
| All | 222 | 43.9% | 59.2% |
| Treatment 9 | 141 | 44.1% | 62.1% |
| Treatment 10 | 81 | 43.6% | 54.3% |
| General encounters | 132 | 51.8% | 64.4% |
| Sleep cluster | 68 | 58.4% | 55.9% |
| Under 20 training encounters | 39 | 29.2% | 32.1% |
| 20–99 | 48 | 45.5% | 56.2% |
| At least 100 | 135 | 68.2% | 68.1% |
| Omit recipients 218 and 233 | 62 | 31.6% | 46.0% |
| Known same sex | 58 | 40.4% | 51.7% |
| Remove overlaps with 0375 | 170 | 41.8% | 52.6% |
| At least five seconds apart | 207 | 45.4% | 60.6% |
| Within five minutes | 118 | 47.4% | 59.3% |
| Earlier date blocks alone, counts available | 155 | 42.2% | 56.5% |
| First length instead of total | 222 | 40.9% | 54.3% |
| Clock time instead of duration | 222 | 38.0% | 44.8% |

The training count cutoffs are descriptive. The 95% interval on
resampled seven-day blocks with counts recalculated was 40.2–61.8%.
Resampling dates with predictions fixed gave 40.2–59.8%. Both
intervals are unstable. At least one recipient pair went missing in
18,358 and 18,868 of 20,000 draws respectively. We averaged over
the pairs left in each draw. Synchronized day reversals gave
p = .793, and permuting measurements among selected records within
the caller, day, context and channel gave p = .850, 19,999 draws
each. Counts were kept fixed in these tests.

## Reproduce

The local labels and detector tables from 0375 suffice.

```sh
d=experiments/0384-often-addressed
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
```

## What changed

Keep interaction frequency as a control. The apparent success on
the most represented individuals is insufficient to predict a
shared cue for arbitrary pairs of listeners. Natural frequencies
and equal weighting address different questions.
