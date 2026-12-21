# 0180 · Who called first?

[Plan](PLAN.md) · [Results](results.json) · [Listen locally](http://127.0.0.1:8180/)

**The clearest improvement was finding quiet calls.** On the 25
exchanges that both methods could score, the original [0140 rule](../0140-who-answered/README.md)
got the observer’s order right 16 times. The new method got it right
23 times. All seven changes were corrections. It also made more false
switches on solo recordings. The [comparison](../0195-same-exchanges/README.md)
includes a control trained entirely on other birds.

Open the [local listening report](http://127.0.0.1:8180/). Try 08 for a
clean exchange, 12 for an overlap that gets reversed, 19 for the right
order with two identical name guesses and 11 for a missed file.
Select “Corrected” entries to hear the seven recoveries. No grading.

## The separate solo test

Freeze the broad spectrum classifier chosen in 0179. Look for other
descriptions in the local Xeno-canto collection that identify one
named adult calling. Require matching sex metadata, no uncertain
identification, and exclude the original 0139 descriptions and
0150 case list. Of 195 candidates, 194 yielded usable, distinct
waveforms. These include 116 recordings of the two partners,
Necklace and Half Dome. Remove **all 77 test dates** from training,
leaving 148 labeled solo clips. Standardize on training data and fit
balanced logistic regression with C = 0.1. Input is the 38-value
spectrum from 0179, pooled over detected events. No text, date, site,
device or name enters the acoustic features.

| Observer | Predicted Half Dome | Predicted Necklace |
|---|---:|---:|
| Half Dome | 48 | 9 |
| Necklace | 12 | 47 |

That is **95 correct in 116** and 81.9% balanced accuracy
(95% date-weighted range 75.5–87.8%). AUC was 0.916. Quiet audio
gave 51.5% balanced accuracy and count 49.1%. The older 0139
descriptor also scored 95/116. Giving each of 15 matched dates equal
weight, the model ranked the two birds correctly 90% of the time
at the same site with the same device. Also matching count left just
seven dates, all ordered correctly.

A single observer supplied the labels. The two birds differ in sex.
This is an additional set of descriptions from the same archive,
with overlapping years. It cannot establish general identification
of unseen individuals. The exchange experiments are retrospective
and were used to refine the detector. The 23 studies share data.
Their intervals and permutation tests describe individual comparisons
without a correction for searching across hypotheses.

## Study index

| Question | Evidence |
|---|---|
| Do crows share a timing curve? | [0173 template](../0173-shared-tempo/README.md) · [0174 scaling](../0174-how-slowing-scales/README.md) |
| What can we anticipate? | [0175 next beat](../0175-where-the-next-beat-falls/README.md) · [0176 beat correction](../0176-phase-stability/README.md) · [0177 length](../0177-count-from-drift/README.md) |
| Which cues travel across dates? | [0178 tempo](../0178-tempo-and-identity/README.md) · [0179 voice](../0179-voice-across-dates/README.md) · [0181 sex](../0181-sex-or-voice/README.md) |
| Can we tell the partners apart? | [0182 clear turns](../0182-shared-microphone/README.md) · [0183 full set](../0183-hard-exchanges/README.md) · [0184 controls and duplicates](../0184-pair-specific-signal/README.md) |
| Does it work among same-sex birds? | [0185 individual comparisons](../0185-same-sex-identification/README.md) · [0186 same day](../0186-same-day-lineup/README.md) |
| Can we recover quiet partners? | [0187 detector](../0187-quiet-partner/README.md) · [0195 identical clips](../0195-same-exchanges/README.md) |
| Are two birds present? | [0188 duets](../0188-solo-or-duet/README.md) · [0189 four other pairs](../0189-other-duets/README.md) · [0194 leave a pair out](../0194-unfamiliar-pairs/README.md) |
| When does the second bird enter? | [0190 localization](../0190-finding-the-reply/README.md) · [0191 marked transitions](../0191-changing-voices/README.md) · [0192 simulated replies](../0192-fake-replies/README.md) · [0193 false alarms](../0193-first-change/README.md) |

## Shared methods and reproduction

The timing runs use the 0160 split and 0170 additions. Exclude
American Crow development contributors from the main held-out
recordings of all species. Use at least five contributors per
species in the main multi-species estimates. Average forecasts
within sequence, then within recording, contributor and species.
Use 3,000 sets of exponential weights shared by contributor for
central 95% intervals. The separate pulse, named and video checks
use their own earlier sampling rules. Times use 10 ms steps.

For voice tests, accuracy balanced over two classes is the mean
of their two recall rates. AUC is the fraction of opposite-class
comparisons in the correct order, with half credit for ties.
The solo uncertainty range uses 5,000 exponential reweightings
of calendar dates. This keeps observations on each date together.
It does not sample new birds or observers.

Run from the project root with the existing local corpus, database
and intermediate data from 0139, 0147, 0160 and 0170. Earlier marks
and roles come from 0140, 0150 and 0159. The following reruns all
23 studies and builds the self-contained local report.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=pipelines/representation/.venv-birdnet/bin/python
for d in experiments/017[3-9]-* experiments/018[0-9]-* experiments/019[0-5]-*
do
  case "$d" in
    experiments/0179-*) "$py" "$d/voice.py" ;;
    experiments/0180-*) "$py" "$d/extra.py" --extract ;;
  esac
  "$py" "$d/run.py"
done
"$py" experiments/0180-unseen-named-calls/report.py
python3 -m http.server 8180 --bind 127.0.0.1 --directory data/experiments/0180-unseen-named-calls/report
```

The player also opens offline from
`data/experiments/0180-unseen-named-calls/report/index.html`.
Audio and per-recording intermediates stay under the ignored data
directory. The player links to each original recording and license.

**What changed.** Use the model to rank the voices in candidate exchanges for review. Require stronger independent evidence before applying individual names to field recordings.
