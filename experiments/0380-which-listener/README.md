# 0380 · Which listener gets the longer sound?

**The rule learned from other callers reached 55.7% in a different
group of bats. It missed the planned evidence thresholds.** A simpler
rule, assigning the longer sound to the recipient addressed more
frequently by other callers, got 59.1% on the same comparisons.

[Plan](PLAN.md) · [Full results](results.json) ·
[Original pilot](../../batgpt/experiments/0001-names/README.md) ·
[Waveform test](../0381-who-hears-it/PLAN.md)

## A test across all ten pairs

The pilot involved three callers and two male recipients. Here
the five members of another group of Egyptian fruit bats all take
turns as callers and possible recipients. Sex is unknown for three.
For any two recipients, hold the caller and a block of dates out
of training. Learn which recipient got more voice time in the first
250 ms, on average, from the other two callers. Pick that recipient
for the longer of the two held-out sounds. Split ties evenly.

Both interactions in each test came from the same caller, date,
microphone channel, sleep-cluster context and treatment. Both
animals were present beforehand and stayed afterwards. Of 6,160
eligible records, selecting the closest two times within 30 minutes
for each recipient pair per caller per day gave 555 comparisons
from 960 files. Median gap was 143 seconds. The same recording can
serve more than one comparison. No file was shared between the
training and test partition of any fit.

Of 555 comparisons on 98 dates, 505 on 96 dates had five or more
training examples left. The 103 fits used 5 to 107 comparisons.
Each of the ten recipient pairs counts equally. We report the
raw numbers of correct assignments for context.

| Recipients | Correct | Recipients | Correct |
|---|---:|---|---:|
| 207 and 210 | 28/47 | 210 and 220 | 23/37 |
| 207 and 215 | 51/101 | 210 and 230 | 2/4 |
| 207 and 220 | 89/134 | 215 and 220 | 30/46 |
| 207 and 230 | 39/72 | 215 and 230 | 4/6 |
| 210 and 215 | 12/24 | 220 and 230 | 11/34 |

Seven pairs scored above half. Pooling gives 289/505 (57.2%).
Giving each caller equal weight within each pair gives 58.2%.
Removing one recipient at a time gives 54.1–59.0%.

The 95% interval refitting on resampled dates was **44.9–63.7%**
and on resampled seven-day blocks **44.5–63.7%**. Of 10,000 draws,
242 day and 150 week samples lost at least one of the ten pairs.
We averaged over the remaining pairs in those draws. Synchronized
date reversals gave p = .0764 and permuting distinct recordings
within caller and day gave p = .0873, each with 9,999 refits.
These tests assume sign symmetry by date or exchangeability within
caller and date conditional on the selection. They do not account
for variation between colonies.

## Checks and competing explanations

| Rule | Scored | Recipient pairs equal |
|---|---:|---:|
| Total voice time, first 250 ms | 505 | 55.7% |
| Train on earlier blocks only | 316 | 57.4% |
| At least five seconds apart | 457 | 55.8% |
| No more than five minutes apart | 274 | 47.5% |
| First detected segment alone | 505 | 46.8% |
| Clock time alone | 505 | 46.8% |
| More interactions from other callers → longer sound | 505 | 59.1% |

The last rule counts all eligible interactions outside the test
block from the two other callers. Nine recipient pairs scored above
half. Where its direction disagreed with the learned duration rule,
the latter scored 35.5% over 63 comparisons with recipient pairs
weighted equally. These checks share data with the first analysis.

In the original pilot group the main rule reached 59.1% on 451
comparisons, 58.7% after dropping the original two-recipient
contrast. It dropped to 49.8% omitting recipient 216. Applying the
learned directions to *new* callers after the groups were rearranged
gave **38/53**, or 64.6% giving the six recipient pairs equal weight.
All six recipient pairs came from the original pilot group.
Caller 215 contributed 37 of 53 comparisons. There was no comparable
test of the second group's recipients after the reshuffle.

## Reproduce

With the local annotation and detection tables available

```sh
d=experiments/0380-which-listener
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/listeners.py"
"$py" "$d/run.py"
"$py" -m pytest -q "$d"
```

## What changed

A simple measure of how often a bat receives these interactions
is worth testing alongside any recipient classifier. Detected
duration could reflect differences in interaction intensity,
recipient behavior, position, overlapping voices or detector
sensitivity. This observation cannot establish individual names.
