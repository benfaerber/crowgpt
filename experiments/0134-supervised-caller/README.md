# 0134 · Can a model learn which bird a reviewer sees calling?

**No reliable caller ranking.** On held-out clips the supervised model
matched 36 of 70 choices (51.4%, one-sided randomization p = .469).
Choosing the larger bird matched 38. Moving the audiovisual measurements
away from the call matched 42. There is no evidence here that matching
motion to the caw helps identify its source.

## What went into the test

We used one person's two first-review exports. The reviewer watched muted
video with a highlighted interval. The labels describe a visual judgment.
Neither deck supplies acoustic ground truth about the caller. These same
recordings informed earlier experiments, so this is internal validation.
The [plan](protocol.md) preceded fitting and scoring the new model.

| Human judgment | All reviews | After screening repeats |
|---|---:|---:|
| A | 37 | 37 |
| B | 35 | 33 |
| Neither | 33 | 33 |
| Unclear | 12 | 11 |
| Both | 2 | 2 |
| Total | 119 | 116 |

Every card has a distinct recording and uploader key. The 0133 thumbnail
screen across both decks flagged two groups of likely reposts (two and
three cards). We kept the first card in each group in deck order. This
can miss edited copies. The 70 retained A/B choices trained a ranking
model. A second model used all 116 labels to predict whether the reviewer
would name one bird. We made no assumption about which bird was calling
on an Unclear, Neither or Both card.

## How the ranking works

1. Use the existing pair of moving grayscale crops, 41 frames sampled
   at 25 Hz around the caw midpoint, and the shared 700–4500 Hz audio
   level in 40 ms bins. Use the same visual coordinates as the existing
   head annotations. The two birds hear the same recorded audio in this
   analysis, so only its alignment to differences in motion can rank them.
2. Estimate a head center from the midpoint image using a tree ensemble
   trained on approximate head marks from 0132. The mark is fixed in
   crop coordinates throughout each clip. Head movement or an incorrect
   track can carry the bill beyond this region. Held-out center error
   had a median of 10.7 pixels in a 224-pixel crop. Of 144 marked heads,
   112 fell within 32 pixels. There are no reference centers for 0133.
3. Measure motion near the head and in the surrounding crop. In each
   region use activity, motion at onset, middle and offset, a reversible
   change of pose and darkening. Add four alignment features per region
   comparing the audio level with pose, darkness and movement, and changes
   in level with movement. The video baseline has the call boundaries but
   never sees the measured envelope.
4. Subtract B's features from A's and fit a regularized linear model to
   +1 for A and −1 for B. The model has no intercept. Exchanging the two
   birds negates the margin. Training-fold RMS scaling and clipping limit
   the influence of extreme features. The margin is not a probability.

We split each deck into five folds before fitting. Each test fold was
absent from both the caller fit and the head locator. For every training
card the locator also excluded that card's own fold. All 70 single
choices received one out-of-fold ranking. The randomization test refit the
ranking in every fold under 9,999 independent random A/B flips, keeping
the label-free image features fixed. See [results.json](results.json)
and the [frozen analysis files](frozen.sha256).

## Ranking results

| Rule | First deck | Second deck | Overall |
|---|---:|---:|---:|
| Motion and measured audio | 20/45 | 16/25 | **36/70** |
| Motion and call timestamps only | 15/45 | 15/25 | 30/70 |
| Shift both video and audio ±320 ms | 28/45 | 14/25 | 42/70 |
| Shift only the measured envelope ±320 ms | 16/45 | 14/25 | 30/70 |
| Larger midpoint box | 26/45 | 12/25 | 38/70 |

The two shift controls average the early and late margins of the same
trained model. They retain the midpoint head estimate. Nearby windows
can contain part of the same call or a different call. The shifts test
the value of precise timing. The apparent lead of the shifted control
does not establish a fixed synchronization error.

The combined model got 12 choices right that the video model missed
and lost 6 in the other direction. That apparent gain did not hold up
across splits. In a separate transfer test, fitting on the first deck
alone and predicting the second gave **10/25** for both combined and
video, versus 12/25 for size. The second deck used more permissive
tracking requirements. Its 16/25 cross-validation result above includes
other second-deck cards in training.

## Can we at least identify clips a reviewer can grade?

A logistic model used the means and absolute differences of each pair's
features. Its held-out ROC AUC for a single A/B choice was .652. At its
default threshold it classified 69 of 116 cards correctly. Always expecting
a single choice scored 70 of 116. The first-to-second deck AUC was .707
with 25/44 correct. We did not use this model to filter the caller test.
It measures how often the reviewer picks a side, not whether a bird
actually vocalized.

## Post-hoc checks

* Ten additional five-fold splits repeated head fitting and ranking
  (seeds 135–144). The combined model averaged 28.8/70, range 27–33.
  Video averaged 31.8 and the shifted control 36.1. These are repeated
  views of the same examples. They confer no additional sample size.
* Restricting both training and testing to the first deck, substituting
  the marked head centers for predicted centers left combined performance
  at 20/45. Better midpoint placement alone did not rescue this model.

The [check results](checks.json) are separate from the primary test.

## Reproduction

Run from this directory on Linux with the two local first-review exports
and 0133 caches in place. This uses NumPy, SciPy, scikit-learn, Pillow
and the same repository modules as 0133. The repeated split check uses
five forked CPU workers.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c frozen.sha256
/usr/bin/python3 dataset.py
/usr/bin/python3 locate.py
/usr/bin/python3 motion.py
/usr/bin/python3 run.py
/usr/bin/python3 checks.py
/usr/bin/python3 -m unittest -v test_0134
```

The fitted locator, ranking weights, single-choice weights and per-card
predictions stay under the ignored `data/experiments/0134-supervised-caller/`
directory. For a research check on a new 0133-format pair, run
`/usr/bin/python3 predict.py pair.npz 0.24` with the actual call duration
in seconds. The file needs moving uint8 grayscale crops `pixels` of shape
(2, 41, 224, 224) and a shared 41-bin `db` vector. Use only the locally
trained locator file. The final fit uses all available training labels.
Only the separately saved out-of-fold predictions measure performance.

## What changed

Keep this model out of field use. Before collecting more forced choices,
test whether a time series of visible bill opening tracks the audio on
clear side views. Mark opening and closing frames without showing the
audio interval, then compare them with real and displaced caw times.
That separates a failure to measure the bill from a failure to identify
which bird made the sound.
