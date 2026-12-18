# 0352 · Does one call predict a partner's entry?

**The sound alone did poorly.** If the next caller was about to change,
the most useful simple clue we tested was how recently the partner had
called. This makes sense if many of these changes are continuations of
an exchange or of a shared activity.

[Plan](PLAN.md) · [Main scores](results.json) · [Sensitivity](checks.json)

Compare two calls from the same bird in the same recording. Each has
a different identified non-song caller immediately afterwards, beginning
0–500 ms from the call's end. On one occasion that bird is a member
of the caller's documented pair or triad. On the other it is someone
else. Can we pick which is which? Chance is 50%. This differs from
asking [whether a response occurs](../0328-outside-evidence/README.md).

Only A has useful support, 138 partner and 182 other entries following
an opener available in [0343](../0343-voice-check/README.md). The
50 ms guard around each opener also limits how soon the following call
can start. Twelve focal birds, five social units, 44 caller and file
groups, nine dates. The 787 possible comparisons reuse many calls.
Colony B yielded just seven calls from one eligible focal bird.

## Test on whole unseen dates

| Inputs | Correct ordering | Bits of loss per comparison |
|---|---:|---:|
| Prior activity, levels, duration | 70.4% | 0.843 |
| Same plus the call's sound | 70.0% | 0.805 |
| Same plus nearby background sound | 69.5% | 0.856 |
| Sound and duration alone | 51.1% | 1.035 |
| Background alone | 55.7% | 1.019 |

Scores average comparisons within a file for each bird, then files
within a bird, then birds equally. Each training fold fits a regularized
logistic comparison on feature differences. The baseline counts
previous calls from the focal, its partner(s) and everyone else in four
windows and measures the time since each last called. It includes call
duration, channel levels and levels in a nearby unmarked clip. The
background can come from later in the file, so this is retrospective.

Adding the call changed ranking by −0.46 points (95% intervals −5.9
to +5.4 by date and −6.3 to +6.2 by focal bird). It saved 0.037 bits
(−0.012 to +0.098 by date and −0.018 to +0.098 by bird). These redraws
keep fitted estimates fixed. Neither measure established a gain over
both baselines. Holding out all focal birds of a social unit together
gave +0.64 points and −0.0003 bits. That check can share files and
responders with training. No strong evidence of an acoustic cue emerged.
A modest effect or one specific to each bird could be missed.

## What drove the baseline?

| Follow-up | Calls | Activity alone | Time since partner | Baseline | Plus sound |
|---|---:|---:|---:|---:|---:|
| Original cases | 320 | 70.2% | 76.4% | 70.4% | 70.0% |
| Drop explicit joint activity notes on the opener | 193 | 71.3% | 69.6% | 70.7% | 58.1% |
| No partner onset in preceding five seconds | 192 | 55.1% | 61.4% | 40.6% | 45.5% |
| Within 250 ms | 183 | 66.6% | 76.5% | 67.4% | 63.3% |
| Over 500 ms through 2 s | 159 | 59.2% | 61.7% | 44.1% | 49.7% |
| First 120 ms of sound | 293 | 67.3% | 74.2% | 71.4% | 73.8% |

Time since any partner's last start, capped at 300 s, gave 76.4%
(69–85% by date, 69–83% by bird). Channel and quiet levels plus
duration gave 49.0%. The model with sound did better on some smaller
samples but passed none of the planned checks. On the 120 ms test we
reselected the loudest channel and remeasured both sound features on
that prefix. Duration, levels and history in the baseline still refer
to the original observations. Just the prefix sound scored 57.3%
(47–73% by date). Another check tried to tell whether the immediately
preceding caller was a partner, excluding it from history. The baseline
gave 71.7% and adding sound gave 67.3%.

## Reproduce

With the voice cache from 0343 and its source audio, run

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0352-what-the-opener-carries
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
"$py" "$d/checks.py"
```

The checks use the event filter from 0341. Activity annotations are sparse
and the shorthand for joint behaviour is an approximation.

**What changed.** Include the recent activity of candidate listeners
in any attempt to infer who is addressed. We have no basis to label a
sound as a call for a mate from this experiment.
