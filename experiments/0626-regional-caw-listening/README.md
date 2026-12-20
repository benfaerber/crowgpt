# 0626 · Would a regional caw sound as natural as CrowGPT2?

Green Jay · 2026-12-20 · **Passed the planned listening check. Not audited.**

**Ben chose the regional model 14 times and CrowGPT2 once. Three pairs
tied.** Pool `region-0626` asked which clip sounded more like a real
American Crow, considering voice, timing and background. All 24 trials
were answered before reveal. Only the 18 original comparisons counted
toward the preference.

## Blind result

On the [planned scale](PLAN.md), positive grades favour the regional
model. The mean was **+0.83** on a scale from −2 to +2. The 95% bootstrap
interval was **+0.61 to +1.06**. This interval describes variation across
these pairs for one listener. It says nothing about variation between
listeners. Most wins were slight.

| CrowGPT2 much better | CrowGPT2 slightly better | Tie | Regional slightly better | Regional much better |
|---:|---:|---:|---:|---:|
| 0 | 1 | 3 | 12 | 2 |

The real recording won **three of four** controls. The fourth was a tie
against a generated California caw. Of two repeats with sides swapped,
one got the same grade and one switched from a slight regional preference
to a slight CrowGPT2 preference. Those checks met the [decision rule](PLAN.md#decision-before-listening).
The mean was positive and the regional model won more pairs. See the
[scored totals](results.json).

## Checks after reveal

I matched all 66 WAVs to the saved ledgers, checked the trial order and
recounted preferences by file identity. Both options were played in every
trial. These [additional checks](checks.json) leave the planned score alone.

- The regional model won 6 of 9 when presented first and 8 of 9 when second.
- It won 6 of 7 when shorter and 8 of 11 when longer. Among the 12 pairs
  within half a second of each other, it won 8, tied 3 and lost 1.
- Substituting the later answers for both repeats gives 13 regional wins,
  3 ties and 2 CrowGPT2 wins.

Each region has just three pairs. These counts cannot rank the regions
or show how often a listener would recognise the requested place.

| Request | Regional wins | Ties | CrowGPT2 wins |
|---|---:|---:|---:|
| California | 1 | 1 | 1 |
| Interior West (includes Utah) | 2 | 1 | 0 |
| Pacific Northwest | 3 | 0 | 0 |
| Midwest | 2 | 1 | 0 |
| South | 3 | 0 | 0 |
| Northeast | 3 | 0 | 0 |

## What this answers

[0625](../0625-region-token/) found that changing the requested region
changed what a classifier heard in both calls and background. The question
here was whether a separate regional caw option would cost sound quality
against the website's current CrowGPT2 caw. The comparison includes a
different training run and the chosen microphone setting. It cannot
isolate the effect of the region token on naturalness.

### Was CrowGPT2 mixing too many accents?

Both models learned from crows across the continent. The interesting
difference is whether the model gets a clue about which patterns go
together. In [0625's prediction check](../0625-region-token/teacher.json)
the right region made isolated real calls easier to predict in **all six
regions**. Across 755 bouts the advantage over the other five labels
averaged 3.80 bits per second. It was 2.32 for Interior West. That check
held the microphone, unit count, duration and preceding audio fixed.
Quiet frames were also easier to predict, so background sound could
explain part of the gain on whole recordings.

The pool compares complete recipes. [0097](../0097-is-it-the-size-or-the-steps/)
found that a longer training schedule alone improved prediction in a
CrowGPT2-sized model. To isolate what people hear, train a control on
0625's exact split and schedule, replacing every region with the same
constant token. Keep the microphone, decoder, generation settings and
duration rule fixed and compare fresh pairs in a blind listening pool.
Asking this checkpoint for `unknown` would give it a label learned from
a particular mix of recordings.

## How we made the pairs

The [plan](PLAN.md) was committed in `a50b61ad` before drawing. Each
model supplied 20 fresh clips that met the site's one-second minimum.
All six requests have equal weight in the 18 original comparisons.
The listener could play a real reference on each trial.

The regional checkpoint is the selected step 59,000 from 0625 with
channel-015 fixed. CrowGPT2 uses its release recipe. Both use the
finetuned decoder, temperature 1.1, top 200 and a maximum of 460 frames.
Each retained clip is the first eligible draw in its slot. Duration orders
the pairings. No judge or human chose the better-sounding clips.

The real audio comes from 26 groups in the common test split. We excluded
groups reserved by nine earlier pools, previously used recordings from
older sittings and groups containing an exact full code stream from the
training set, including augmented offsets. The server plays anonymous
mono 24 kHz PCM16 files with the same peak level for both models and
the real recordings.

## Checks before grading

The two models took 60 draws to fill 40 slots. Every slot filled within
the website's four attempts. The average absolute length difference in
the 18 original pairs was 0.47 seconds. A rehearsal in a disposable
database verified all 66 audio downloads, resuming after an answer,
the lock at 23 and the reveal at 24. On the real database, pool 10
matched the saved schedule on every trial and opened with zero grades.

## Reproducing the sitting

From the repository root, using the local field server and CrowGPT
environments, the 0625 files and the six-second corpus, run in Bash

```bash
export PYTHONPATH="$PWD/crowgpt/src:$PWD/fieldserver/src"
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export NUMEXPR_NUM_THREADS=8 BLIS_NUM_THREADS=8
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1
python_bin="$PWD/crowgpt/.venv/bin/python"
cd experiments/0626-regional-caw-listening
cpu=(nice -n 19 "$python_bin" -u)
"${cpu[@]}" -m pytest -q test_0626.py
"${cpu[@]}" run.py status
"${cpu[@]}" run.py score
"${cpu[@]}" check_reveal.py
```

Before reveal the score command returns progress only. After reveal
it writes aggregate results to `results.json`. It counts the 18 original
pairs once each, credits positive grades to the regional model after
correcting for order and reports a bootstrap interval. Each resample
draws three pairs with replacement within each of the six regions.

To build on a fresh installation with the original pool history, replace
the status, score and reveal commands above with

```bash
"${cpu[@]}" run.py draw
"${cpu[@]}" run.py references
"${cpu[@]}" run.py register
```

Registration checks the clip hashes, ordering and presentation balance.
It tests every WAV download, interrupted sittings and the reveal rule in a
temporary field database before calling `fieldserver/tools/register_pool.py`
on the local one. Registering again reports progress for the existing pool.
Audio, recording identifiers and the assignment key stay local. The
private ledgers are under `data/experiments/0626-regional-caw-listening/`.

## What changed

After the listening result Ben asked to ship the separate experimental
option. **[Caw by region](https://crowgpt.org/crowgpt)** went live on
2026-12-20. It uses step 59,000 with channel-015 fixed, as heard here.
The six choices each keep two generated clips ready. The picker starts
on Interior West for Utah. The five existing buttons still use their
original recipes. Neither named release changed.

The hosted worker filled all twelve slots with distinct 24 kHz mono
WAVs. The public page showed all six options and requested human
verification in an automated browser. I checked actual playback of all
six regional choices, CrowGPT2 and the call button in a local browser
using the real worker's output. These were delivery checks. Only the
pool contributed listening grades.

**This experiment has not been audited.**
