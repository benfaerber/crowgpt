# 0359 · Who calls with whom?

**An offline notebook for the rook results.** Open
`data/experiments/0359-social-notebook/index.html` in a browser.
The data, sound, plots and scripts are inside it. It runs without
a server, makes no network requests and collects no judgments.

## Three things to try

1. Select Gigi. Of her 969 separately marked calls and Bashir's
   1,000, **104 combinations** began within one second. Each bird
   ranks the other first after dividing by the geometric mean of
   their totals. Then select Feisty, Merlin or Leo to see a miss.
2. Switch between the four timing rules. Of 16 birds with listed
   mates, a mate came first for **13** with separate calls,
   **12** with two-name overlap notes, **14** with both, and
   **8** using calls more than 2 and up to 12 seconds apart.
   Remove 28 March in B and the first number drops to 11. None of
   these measures establishes whom an individual call addressed.
3. Play the examples at normal or half speed. The listener correctly
   names four alternating calls by mates and another four by birds
   with different social ties. It also turns three calls by one bird
   into an apparent exchange. The final two examples give the model
   the exact overlap boundaries. It recovers both names in one and
   neither in the other.

Every prediction in the five deliberately chosen examples comes
from a model that did not train on the recording date. The examples
illustrate errors and successes. Use the full denominators below
the player to estimate performance. The notebook keeps the human
observations and model predictions separate.

## Where the numbers come from

- [0340](../0340-social-timing/README.md) provides individual
  onsets, scores, social units and the independent recount.
- [0341](../0341-within-five-seconds/README.md) and
  [0364](../0364-across-the-array/README.md) test local activity
  and a stereo measure related to location.
- [0360](../0360-overlapping-birds/README.md) provides strict
  participant sets and date resampling for the first three rules.
- [0356](../0356-continuous-rooks/README.md) and
  [0357](../0357-audio-confidence/README.md) find changes from
  continuous sound. [0362](../0362-mixture-listener/README.md)
  identifies marked overlaps.
- [0358](../0358-unheard-dates/README.md) supplies the additional
  dates panel and the audit of 90 flags without a reference answer.
  The top quarter of marked pairs had both names right on 16/16,
  from 11 pairs on six dates. [0398](../0398-new-combinations/)
  checks which of these pairs had appeared together before.

## Reproduce and check

Use the local inputs and cached predictions from those experiments.
A local `credits.json` in the output directory supplies the original
attribution and reference links as title, URL pairs. The builder
leaves a key to the five excerpts there too.

```sh
d=experiments/0359-social-notebook
p=pipelines/representation/.venv-birdnet/bin/python
"$p" -m pytest -q "$d"
"$p" "$d/run.py"
node "$d/check.cjs"
```

The headless browser check uses the existing Playwright installation,
with networking disabled and audio output muted. It tests every date
omission under every rule against Python rankings, all 22 birds,
waveform playback and seeking, and layouts down to 320 pixels.
The small Python tests use artificial calls.

**What changed.** A first-place score now comes with the losing
candidates, six unpaired birds, variation across dates and audible
counterexamples. No new hypothesis test or listening score was added.
