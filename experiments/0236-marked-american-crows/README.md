# 0236 · An independent count check in marked American Crows

The 0139 detector matched the annotated number in **156 of 175 adult
call recordings**. Seven of the disagreements have a different unit in
the notes. One row explicitly describes a series of four caws and puts
one in the count column. A second says three. Dropping every explicit
series after this audit gives **156/168**. The result is useful for
short edited adult sequences, with weaker coverage of begging bouts.

[Design](PLAN.md) · [Full counts](results.json) · [Next test](../0237-begging-within-bird/README.md)

## Recovering the sample

Of 604 American Crow recordings in one 2006 series, 34 have zero or
multiple annotation rows, 72 lack usable sex or age, and another 27
lack one complete, unambiguous individual code. All 471 remaining
waveforms are distinct by decoded hash. Their labels include 175 adult
ordinary calls, two other adult recordings, 225 juvenile begs and
69 other juvenile recordings. Thirty of 41 working IDs span more than
one date. The recordings cover 23 dates, 15 site strings and ten
four-letter territory groups. These codes are useful for blocking.
They do not establish relatedness or identify every sound in a file.

Correct two spellings of the word bird. Block two variants of a
territory code ending in L or O together after finding the same tag,
age, sex, day and location in adjacent entries. This reduces 42
literal IDs to 41. Do not repair an extra letter in a different ID
or infer the age or sex of an unknown caller. Read-only lookup,
per-file features and local identifiers stay under the data directory.

## What a count means

| Label | Exact count, 0139 | Equal territory weight | Territory mean absolute error | Duration only, exact | Tuned peaks, exact |
|---|---:|---:|---:|---:|---:|
| Adult call | 156/175 | 88.9% | 0.49 | 42/175 | 156/175 |
| Adult, series comments excluded¹ | 156/168 | 93.9% | 0.07 | 43/168 | 156/168 |
| Juvenile call | 18/20 | 94.2% | 0.06 | 6/20 | 16/20 |
| Juvenile beg | 182/225 | 57.3% | 1.91 | 149/225 | 187/225 |
| Begs with count above one | 53/81 | 57.2% | 2.27 | 21/81 | 52/81 |

¹ Post-hoc unit check, also purging shared dates and locations in
the baselines. The main baselines hold out a territory at a time
within label and age. Fit a straight line to file duration and round
to at least one, or choose the lowest territory-weighted mean
absolute error over 144 local peak settings. These controls already
know which label they are counting. Full results include the stricter
purge, constant controls and quality checks. No training is needed for
0139. Its 10 ms band-energy gates and width rules are unchanged.

Single begs make up 144/225 files. Always predicting one gets all of
those right. Some small territories have only hard examples, so the
raw 81% begging agreement overstates transfer. The recordings may be
selected and cropped. Equal counts need not imply correct onsets,
offsets or source attribution.

Run `pipelines/representation/.venv-birdnet/bin/python experiments/0236-marked-american-crows/run.py`
from the repository root with the existing corpus.

**What changed.** Use the recovered labels to test vocal state and
identity. Retain the simpler 0139 counter for edited caw sequences.
Do not treat an energy-peak count as a count of begging requests.
