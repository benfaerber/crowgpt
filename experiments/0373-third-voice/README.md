# 0373 · Who else was calling?

A network trained with synthetic **pairs** identified all three rooks in
**63/190** observer-marked groups of three. The same architecture trained
on single-bird calls got 35. The model knew each interval, the local
roster and how many names to supply. A group can include successive
sounds. Nothing here requires all three to be vocal at the same instant.

[Plan](PLAN.md) · [Results](results.json) · [Two-bird model](../0362-mixture-listener/README.md)

## Recovering three names

0369 often found two valid names in larger groups. We kept the 0362
classifiers frozen, passed them each whole mark and took their three
strongest outputs. No training on triples, genuine group recordings
or the test date. This development test uses 875 non-song group marks
of at least 80 ms with a fully readable list of participants. Exactly
190 carry three names. We verified both classifiers against all 383
previously tested two-name clips before scoring.

| Three-name marks | A | B | Pooled |
|---|---:|---:|---:|
| Mixed model, all three | 23/111 | 40/79 | 63/190 |
| At least two of three | 83/111 | 74/79 | 157/190 |
| All three, equal dates | 30.2% | 58.1% | **43.3%** |
| Single-call training, equal dates | 6.5% | 38.4% | 21.5% |
| Whole triples shuffled within date | 14.5% | 23.4% | 18.6% |

Each of 17 dates counts once. The smaller roster in B makes recognition
easier and contributes almost half these dates. With 20,000 resamples
of dates within colony the interval for the pooled estimate was
32.1–56.4%. The paired gain over the shuffle expectation was 24.7
points (16.8–32.6). No draw out of 19,999 shuffles reached the observed
score (Holm-adjusted p = .0001). These shuffles preserve both the
frequency of each bird and the actual combinations in that day's marks.
They break local sequences, which could also help identify participants.

Require 50 ms clear on both sides and 160–2,000 ms total and the
score is 31/115, 36.8% against 17.1% by date. Given four names to supply
the mixed model got 17/82 complete sets (single model 9/82).

## Can it tell when another bird joined?

For A+B+C versus A+B in the same file, supply the common pair.
Choose the interval with the strongest response to any other name.
Match lengths within a factor of 1.25. The result was 72.7% (69.1–80.3%)
over 44 common pairs, 333 distinct intervals and 853 reused comparisons.
The date sign test against 50% gave adjusted p = .00045. Picking the
third strongest output without the common pair scored 72.6%.

**Simply picking the longer interval scored 74.3%.** The main test
passed its chance comparison but gives little reason to use the model
to count callers. In a follow-up split by duration the mixed listener
still scored 65.3% on the 203 comparisons where the triple was shorter
(113/203 before file and pair weighting), versus 76.7% when longer.
The top outsider in the triple really was C in 61.1% by the same
weighting.

When the comparison is A+B+C versus A+B+D and both candidate outsiders
are given, the model correctly assigned C and D **88.4%** of the time.
Here we compare the two differences between the C and D outputs.
44 of 48 common pairs were above half. Requiring both marks 50 ms clear
of others and at least five seconds apart gave 92.9% on 27 pairs.
These are descriptive comparisons. The 905 original comparisons reuse
172 intervals. We average comparisons within file and common pair,
then files per common pair, then common pairs.

The observer could also have missed a quiet participant. Shared birds,
recording conditions and the observer limit generalization. Both
primary comparisons cleared their development criteria. The 0358 calendar
provides a separate check.

## Additional recordings

On [the separate dates](additional.json), **24 of 50** triples
were exactly identified and 48 had at least two names right.
Single-call training got 15 exact. With seven dates weighted
equally, exact recovery was 50.2% (38.4–61.8%) against 14.7%
for within-date shuffling, adjusted p = .0001. Mixed training
recovered all three names in 13/27 in A and 11/23 in B.

Given the shared pair, picking the triple over the double had
40 wins in 50 contrasts across nine common pairs. The weighted
score was 80.3% (74.7–100%, adjusted p = .0304) versus 63.2%
for duration. Only five contrasts came from A. The planned
directions repeated in both colonies, with the pooled intervals
above their references. This small sample does not settle the
comparison to duration. With two candidate outsiders supplied,
the assignments were right in 68/72 comparisons. There were
only 42 distinct marks behind those comparisons.

Among other group sizes the model got all names on 63/97
doubles, 8/21 quadruples, 3/7 groups of five and 0/2 groups of
six. The doubles here use a less restrictive span rule than 0358.

## Reproduce

With the original audio and 0362 weights in the local cache, run from
the repository root. Use `--additional` on both commands after 0358
to score the separate dates.

```sh
crowgpt/.venv/bin/python experiments/0373-third-voice/chorus_predict.py
pipelines/representation/.venv-birdnet/bin/python experiments/0373-third-voice/run.py
```

**What changed.** Use the mixed network as a baseline for identifying
a third participant when the group is marked. The ability to name
three birds does not establish a way of counting them from sound.
