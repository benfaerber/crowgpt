# 0172 · Which way does the rhythm run?

**Even after dropping the first and last calls, timing alone identified
the original direction in 69.9% of American Crow test sequences.**
Across 11 species the corresponding score was 63.1%. A gradual change
extends into the middle of many selected sequences.

[Listen locally](http://127.0.0.1:8172/) · [Plan](PLAN.md) · [Results](results.json) · [Sensitivity](sensitivity.json) · [Additional species](../0171-slowing-across-species/README.md)

## A test that throws the voice away

Take a sequence of onset times, remove the first and last onsets, and
compare the first and last **remaining** time intervals. With six calls
these are the intervals from call two to three and call four to five.
Pick the direction that puts the longer interval last, allowing half
credit for ties. Reversing a sequence of onsets preserves every interval
and reverses only their order. No classifier, audio reversal, pitch
measurement or speaker label enters the rule.

| At least six calls, edges omitted | Runs | Recordists | Correct, 95% interval |
|---|---:|---:|---:|
| American Crow development | 778 | 264 | 73.6% (69.0–77.9%) |
| American Crow test | 1,055 | 311 | 69.9% (65.7–74.2%) |
| Test, clean subset | 231 | 109 | 76.3% (69.2–82.7%) |
| Test, second onset detector | 2,215 | 549 | 63.2% (60.0–66.4%) |
| Common Raven | 369 | 152 | 67.0% (60.6–73.0%) |
| Pooled, 11 qualifying species | 2,745 | 856 | 63.1% (56.7–69.3%) |

In the American Crow test sample the middle intervals grew by 18.3 ms
per step (12.9–23.8). The gap contributed +18.9 ms per step, and
the preceding sound −0.6 ms. Alternative clocks gave 70.4% at the
event midpoint and 69.0% at the half-height rise. Removing **two**
calls at each end of 460 runs of eight or more still gave 64.0%
(58.0–69.8%). Among the 11 species, 10 estimates exceeded half.
The pooled mean slope in milliseconds was less conclusive at +5.9
(−5.7 to +16.8). Direction and size answer different questions.

## How far it travels

For all four-call and longer sequences, use the first and last
intervals with nothing removed. Combine the two 0138 recordist halves,
0141 additional archive decodes and the additional species of 0170.
Exclude mixed video and the long-file stratum. Across 8,661 sequences
from 1,680 recordists in 19 species, 18 species leaned toward slowing.
The species-weighted estimate was 69.0% (64.2–73.4%). This is an average
of within-species estimates, not a raw fraction of 8,661. Some species
have very small samples and the result does not establish each separately.

After seeing these results, repeat using just one sequence per
contributor per species, selected by a deterministic hash of recording
and onset. Also exclude American Crow and Common Raven entirely.

| Sensitivity | Full direction | Middle only |
|---|---:|---:|
| One run per contributor and species | 67.6% | 65.8% |
| Exclude both most sampled species | 68.3% | 61.7% |
| Both restrictions | 66.8% (60.3–73.1%) | 64.7% (56.3–72.8%) |

The last row includes 390 runs across 17 species for the full comparison,
153 across nine for the middle. Apply the five-contributor threshold
separately in every sample. Average runs within recording block, blocks
within contributor and contributors within species. Use 5,000 shared
exponential contributor weights. Treat species as fixed and retain the
same contributor weight across species. Results are exploratory. These
intervals omit uncertainty about selection, event identification, correlated
species and the many comparisons. The repeated same-recordist analyses
in this series are not independent replications.

The second detector uses the trailing rise algorithm of 0143, splits
at intervals over 1.2 s, permits a 10 dB range and requires intervals
of at least 300 ms. Its Common Raven test result was 63.7% (56.7–70.2%).
No step independently verifies that one animal produced all sounds.
This cannot establish intent, semantics, breathing or entrainment.

## Other tests in this series

| Question | Evidence |
|---|---|
| Does a partner mirror tempo? | [0159](../0159-matching-the-partner/README.md) found little support in 24 exchanges. |
| Does a previous train predict the next? | [0160 tempo](../0160-rhythm-across-pauses/README.md) and [0161 count](../0161-repeating-counts/README.md) found little advantage of immediate neighbors over other trains in the same file. |
| Does rhythm restart? | [0162](../0162-tempo-reset/README.md) found shorter intervals after a break. |
| Does call duration predict pace? | [0163](../0163-pace-in-one-caw/README.md) and [0164](../0164-which-side-of-the-call/README.md) show how measured duration and intervals overlap. |
| Can we forecast another call? | [0165 offline](../0165-rhythm-forecast/README.md), [0166 warning time](../0166-forecast-at-the-fade/README.md) and [0167 fixed time](../0167-the-next-quarter-second/README.md) show sensitivity to the timing budget. |
| Can we locate a hidden pause? | [0168](../0168-hidden-boundaries/README.md) and [0169](../0169-boundaries-without-edges/README.md) looked promising. The [fresh sample](../0170-fresh-recordings/README.md) weakened the result. |

## Reproduce 0159–0172

Use the local corpus, FFmpeg, the existing 0138, 0139, 0141, 0147,
0150 and 0151 caches and scripts. The original onset and eligibility
rules are in [0138](../0138-caw-endings/README.md). No new download,
training service or grading needed. Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''
py=pipelines/representation/.venv-birdnet/bin/python
"$py" experiments/0159-*/sheets.py
"$py" experiments/0159-*/run.py
"$py" experiments/0160-*/sequences.py
"$py" experiments/0160-*/run.py
"$py" experiments/0161-*/run.py
"$py" experiments/0161-*/forecast.py
"$py" experiments/0162-*/run.py
"$py" experiments/0162-*/check.py
"$py" experiments/0162-*/pulses.py --extract
"$py" experiments/0163-*/run.py
"$py" experiments/0164-*/run.py
"$py" experiments/0165-*/run.py
"$py" experiments/0166-*/extract.py
"$py" experiments/0166-*/run.py
"$py" experiments/0167-*/run.py
"$py" experiments/0168-*/run.py
"$py" experiments/0169-*/run.py
"$py" experiments/0170-*/extract.py
"$py" experiments/0170-*/run.py
"$py" experiments/0171-*/run.py
"$py" experiments/0172-*/run.py
"$py" experiments/0172-*/sensitivity.py
"$py" experiments/0172-*/report.py
python3 -m http.server 8172 --bind 127.0.0.1 --directory data/experiments/0172-rhythm-direction/report
```

The local report embeds nine normalized Xeno-canto examples, including
an accelerating counterexample, and two illustrative restarts. Examples
are selected for audible changes and signal quality. They are labelled
demonstrations, with no grades or statistics collected from listeners.
The inner click tracks omit the edge calls and keep the actual spacing.

**What changed.** Use middle-interval slowing as a cross-species benchmark
and preserve time order when building timing models. Keep caller identity
and social interpretation as separate questions requiring additional evidence.
