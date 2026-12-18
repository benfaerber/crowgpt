# 0374 · Learning which links to trust

**A mate came first for 7 of 16 birds**, up from 5 in 0356 on the same
23.25 hours of unmarked sound. Our planned threshold was 8. Across
resamples of dates the difference ranged from −1 to +6 birds. The
strongest result is that estimated links better reproduced the
ordering of the human annotations, even for nonpartners.

[Plan](PLAN.md) · [Results](results.json) ·
[Base detector](../0356-continuous-rooks/README.md) ·
[Pair detector](../0369-find-two-voices/README.md)

## Combining detections

We combined two ways of finding a link. For two separate detections
beginning within a second, consider the three strongest names on each
and keep all assignments to different birds. For a putative overlap,
consider the six pairs among the strongest four names. We used
development data from the **other colony** to learn how much weight
to give each possible assignment based on the sound, the detector,
timing and model agreement. Sum the weights, normalize links for the
estimated activity of each bird and choose each bird's highest link
among the rest of the colony. A tied first counts as a miss.

No sex, social labels, names or historical pair counts enter the
weight model. The voice models require labelled calls by the same
birds on other days. The base detector contributing to the opposite
colony's training examples can have seen the focal day. The additional
0358 recordings stay separate.

| Evidence | First in A | First in B | Mate beats alternative of mate's sex | Observer ordering |
|---|---:|---:|---:|---:|
| Observer, separate and short groups | 10/12 | 4/4 | 96.9% | 100% |
| Original listener, 0356 | 5/12 | 0/4 | 72.5% | 64.2% |
| **Combined, all candidates** | **6/12** | **1/4** | **80.4%** | **75.5%** |
| Separate only | 6/12 | 0/4 | 82.4% | 75.4% |
| Groups only | 4/12 | 1/4 | 66.1% | 66.5% |
| Strongest assignment only | 8/12 | 1/4 | 80.4% | 75.6% |
| Correct assignments only | 7/12 | 0/4 | 67.9% | 76.5% |
| Errors only | 5/12 | 1/4 | 76.1% | 71.2% |

The last column compares any two candidates with unequal scores in
the observer network, averaging within each of 22 birds, then over
birds. The full listener agreed 75.6% and 75.2% of the time in A and
B. Strongest assignment retains its estimated weight. The last two
rows use the answer key to remove links while leaving activity totals
alone. **All the mate-first success in B can be reproduced by errors.**

A sex-preserving random reassignment of the full partner graph within
each colony averaged 1.74 first choices (99,999 draws, upper-tail
p = .00149). For A alone p = .00101, for B .496. Resampling entire
dates within colony 20,000 times gave 4–10 birds for the combined
method. These are the same birds and fitted models throughout.

## How much weight is supported by both names?

| Nomination | Top correct / proposed times | Weight on correct assignments / total |
|---|---:|---:|
| Separate changes, A | 410 / 7,887 | 176.2 / 524.6 |
| Separate changes, B | 68 / 898 | 21.4 / 65.7 |
| Short overlaps, A | 74 / 1,952 | 9.4 / 112.1 |
| Short overlaps, B | 51 / 839 | 10.0 / 84.6 |

These denominators include every proposal before screening. A correct
assignment needs both names and unique matching times. For changes
we require the correct order and 0356 matches. For overlaps we require
a two-name mark no longer than one second, a start within 150 ms and
intersection at least half the union. This is stricter on reference
duration than 0369. Some apparent errors include legitimate names
from larger groups, as in 0369. These scores have too many false
positives to treat the weights as a census.

## Additional recordings

On [the separate dates](additional.json), combined links
put a mate first for **five of 16** birds. The base approach
got six, with a date interval for the difference of −4 to +3
birds. The written records on those dates alone gave nine.
Rank against a candidate of the mate's sex was 79.6% versus
71.6% at baseline. Links recorded as mistakes on their own
got five firsts and 72.5%. They include time without an answer
key in [0358](../0358-unheard-dates/README.md). Better pairwise
ordering did not reliably increase the number of first choices.

## Reproduce

Use the saved detections of 0356 and 0369, with the 0362 weights.
The second and third commands can run without the neural network
environment. Use `--additional` on all three after 0358 and the separate
0369 run. Keep the development intermediates for training.

```sh
d=experiments/0374-hearing-partners
crowgpt/.venv/bin/python "$d/other_listener.py"
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/predict.py"
"$py" "$d/run.py"
```

**What changed.** The weights help order relationships on some
recordings. Keep first choice and exact event recovery separate.
The added recordings do not support using the inferred graph as a
substitute for individual identification.
