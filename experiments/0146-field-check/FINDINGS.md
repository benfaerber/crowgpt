# What the existing CrowGPT recordings support

**15 December 2026 · Nine experiments · Local data only**

[Open the local evidence browser](http://127.0.0.1:8146/) for 24 examples,
including counterexamples. The standalone page and its audio files are
in `data/experiments/0146-field-check/report/`.

## 1. The strongest finding is a gradual slowdown

For four or more detected caws, the final interval between **onsets**
exceeded the preceding one 68.0% of the time in held-out American Crow
recordings (2,773 sequences, 519 recordists, 95% interval 64.9–71.1%,
ties split). Across six-call sequences the mean intervals were 469,
494, 523, 544 and 560 milliseconds. The pattern also appeared in
recovered American Crow audio (68.0%, 313 sequences) and mixed-corvid
video soundtracks (69.5%, 259). It survived changes in detection
threshold, measuring each event at its own half-amplitude, and a check
for faint missed calls.

The useful distinction is **gradual slowing versus an extra final delay**.
In sequences of five or more the last increase was 1.6 ms smaller than the
earlier increases, with a 95% interval from 18 ms smaller to 14 ms larger.
The data are compatible with a continuous change in cadence. Breathing,
effort, changes in attention, multiple birds and selection remain possible.

Longer sequences also tended to start faster. In the same recording the
first interval was 83 ms longer for a two-call sequence than for a longer
one. That interval is also the last interval of a two-call sequence.
The three-versus-longer comparison gave 50 ms. This association does
not establish that the bird had already chosen a count.

The sound of the caw itself gave a smaller clue. The final caw could be
picked from the last two at 57.9% across 4,253 sequences. A fixed short
patch gave 55.3%. Comparing calls at the same ordinal in different runs
reduced the patch result to 51.5%. Neighboring runs repeated counts about
as often as random order within a file predicted.

In a separate prefix-only simulation across 46,483 pulses the latest
interval improved fixed-horizon pause AUC from .621 to .637. The benefit
disappeared for pauses relative to current pace. A detector of a longer
wait has limited value as a conversation partner.

[Endings](../0138-caw-endings/README.md) · [Timing](../0141-caw-timing/README.md) · [Forecasts](../0143-predict-the-pause/README.md) · [Shape of slowdown](../0145-where-do-calls-slow/README.md)

## 2. The strongest behavioral lead is juvenile food solicitation

An existing American Crow model distinguished descriptions of young Hooded
Crows begging from descriptions of young birds foraging. It ranked the
begging side higher on 9/10 shared dates. Requiring the same reported site
and recorder model gave 7/8 (two-sided p=.070). Five of those comparisons
mention the same youngster on both sides and all five ranked correctly.
One observer contributed the series. Other family members could be heard.

The score also ranked observed feeding above self-foraging with AUC .88
on separate dates. Day of year alone in the earlier-is-more-dependent
direction achieved about .81. Only three dates explicitly described
refusal. Food delivery, a request, and a response to that request are
different outcomes.

The broader cross-observer check yielded .598 mean AUC (.467–.716)
across four species, with a stronger secondary juvenile-only result.
An AUC of .5 is chance ranking. These scores do not measure the
probability a bird is hungry. A practical use is searching recordings.

| Local capture | Peak three seconds | Status |
|---|---|---|
| 104 | 21–24 s | Overlaps marked begging |
| 105 | 12–15 s | Candidate, no label there |
| 153 | 39–42 s | Candidate, no label there |
| 116 | 51–54 s | Overlaps marked begging |

Both marked recordings ranked in the top four of 29 retained app captures.
Only two positives and incomplete labels preclude a precision estimate.

[Behavior](../0142-begging-or-foraging/README.md) · [Other observers](../0144-young-corvids/README.md) · [Phone check](README.md)

## 3. A named-bird benchmark and a shortcut

In the local Xeno-canto notes, one observer described named Hooded Crow
callers repeatedly. Strict selection yielded **362 recordings, 14 birds
and 175 dates**. Counting alone recovered 90 of 96 observer labels across
12 other birds and dates outside the training set. Two through five calls
mapped closely to the terms attention, contact, appropriation and reporting,
respectively. These are the observer's labels. Independent evidence about
what a listener does in response is missing.

A solo pair classifier scored 72.5% balanced accuracy in a later year,
but the pair are of opposite sexes. Matching site, recorder model, sex and
category gave 62.4% voice retrieval over 74 queries from eight birds.
Performance varied substantially by bird. On real exchanges, order was
correct in 16/25 recordings and both names correct in only eight. The
benchmark is useful. General caller identification remains open.

[Named birds](../0139-named-crows/README.md) · [Exchanges](../0140-who-answered/README.md)

## What I would take to a research discussion

Lead with the cadence profiles, then show the same-day juvenile contrasts
and the reversed example. Ask whether independently coded food transfer
or partner approach can validate a signal after conditioning on the bird,
date, pulse count and pace. The most consequential missing variable is an
independently timed response. A classifier trained on the observer's own
vocal categories cannot supply that evidence.

The archive was used in earlier studies. These are local analysis plans,
not an external preregistration. Dates, names and exact decoded audio were
used where available to limit leakage. Different names can denote the same
observer, and separate files can share birds, locations or edited material.
Intervals describe the sampled units. Holm adjustments apply within the
specified experiment families. No adjustment covers every exploration
across the project. No translation, causal effect or first-in-literature
claim follows.

## Reproduce from the repository root

Use the existing BirdNET environment, ffmpeg, 0102/0109/0119/0126 caches
and local databases. No model download, server write or GPU is required.
Use the original local snapshot. Scanners and the feature caches are keyed
to that snapshot. For an updated corpus, use fresh experiment cache
directories to avoid stale entries. Private caches contain paths and local
metadata and should stay out of version control.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp/mpl
py=pipelines/representation/.venv-birdnet/bin/python
"$py" experiments/0138*/scan.py
"$py" experiments/0138*/run.py --test
"$py" experiments/0139*/features.py
"$py" experiments/0139*/run.py
"$py" experiments/0140*/run.py
"$py" experiments/0141*/recover.py
"$py" experiments/0141*/run.py --test
"$py" experiments/0141*/audit.py
"$py" experiments/0142*/run.py
"$py" experiments/0142*/audit.py
"$py" experiments/0143*/stream.py
"$py" experiments/0143*/run.py
"$py" experiments/0144*/run.py
"$py" experiments/0145*/run.py
"$py" experiments/0146*/run.py
"$py" experiments/0146*/report.py
```

The optional browser command is
`python3 -m http.server 8146 --bind 127.0.0.1 --directory data/experiments/0146-field-check/report`.
The page also works directly from that directory. Keep its WAV files beside it.
