# 0626 · Would a regional caw sound as natural as CrowGPT2?

Green Jay · 2026-12-20 · **Awaiting blind listening. Not audited.**

Open [region-0626](http://127.0.0.1:5100/listen/?pool=10) on the local
field dashboard. The 24 trials contain 4 minutes 34 seconds of audio
if you play both options and the reference once. You can stop and come
back. The server saves each submitted answer and withholds the result
until all 24 are in.

**Which clip sounds more like a real American Crow?** You can play a real
reference on every trial. Compare the two options for voice, timing and
background. Pick “They are the same” if you hear no difference in how
natural they sound. Notes on distracting sounds are helpful.

## What this answers

[0625](../0625-region-token/) found that changing the requested region
changed what a classifier heard in both calls and background. The question
here is whether a separate regional caw option would cost sound quality
against the website's current CrowGPT2 caw. The listener never has to name
a region. Recognising accents by ear remains an open question.

The [plan](PLAN.md) was committed in `a50b61ad` before drawing. Each
model supplied 20 fresh clips that met the site's one-second minimum.
All six requests have equal weight in the 18 original comparisons.
Four real-versus-generated checks and two swapped repeats count only
toward the listening checks. The outcome is a decision for this listener
with a small sample. A tie cannot establish that the models are equivalent.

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
```

Before reveal the score command returns progress only. After reveal
it writes aggregate results to `results.json`. It counts the 18 original
pairs once each, credits positive grades to the regional model after
correcting for order and reports a bootstrap interval. Each resample
draws three pairs with replacement within each of the six regions.

To build on a fresh installation with the original pool history, replace
the status and score commands above with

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

There is a blind listening comparison for the proposed regional caw button.
No quality verdict yet. The website and both releases are unchanged.
**This experiment has not been audited.**
