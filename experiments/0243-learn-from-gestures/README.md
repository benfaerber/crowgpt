# 0243 · Learning a sound distinction from gestures

**A contrast learned from visible displays picked out human-labeled
begging on different recordings.** Its within-file rank was **.809**
on 15 American Crow recordings containing both begging and other
calls. Training only on level-matched pairs lost this ability.
[Plan](PLAN.md) · [Results](results.json) ·
[Video labels](../0238-silent-solicitation/README.md)

## How the model learns

Use silent marks from 22 paired clips, grouped into 19 uploaders.
For each video subtract the mean acoustic feature vector during
non-display intervals from the mean during displays. Each vector
is a unit-length BirdNET embedding of a 450 ms patch. Average the
differences by uploader and normalize the result. The score of a
new sound is its dot product with that vector. The detector uses
the soundtracks to learn the association, but **no human label of
any sound** enters the fit. The pretrained audio encoder is shared
with earlier work. A second fit uses only pairs within 1 dB and has
17 contributing uploader groups.

## Test in a different collection

Of the [0242 audit](../0242-sound-beyond-level/README.md) files,
15 from 15 recordists contain both labels. Compare every reviewed
begging second to each other calling second in the same file. Use
the strongest 450 ms on a 50 ms grid. These are 28 begging seconds
and 107 other seconds. Equal weight to each recordist prevents one
long file from deciding the answer. Ties count half.

| Method | Rank | Bootstrap 95% interval | Win / tie / loss | Adjusted p |
|---|---:|---:|---:|---:|
| Display minus non-display | .809 | .657–.931 | 12 / 2 / 1 | .0034 |
| Train on pairs within 1 dB | .477 | .287–.667 | 6 / 3 / 6 | .599 |
| Band level, descriptive | .562 | .334–.779 | 8 / 0 / 7 | — |

Exact one-sided sign flips on file rank minus .5 with Holm correction
across the two fitted contrasts. The first model also passes a sign
test (one sided, p = .0017 unadjusted). The JSON gives intervals on
the centered statistic as well as the individual ranks. With one
recordist omitted, mean rank ranges from .796 to .867. In 19,999
random reversals of the *training* display labels by uploader,
2.21% scored as high or higher, including the observed assignment
in the denominator. This second check keeps the test cases fixed.

## Where it holds and where it weakens

- Nine mixed files have single-caller labels on both sides. Rank
  .949 with nine wins. One caller at a time can still mean different
  individuals across seconds. Only four files retain pairs within
  1 dB and those give .750 with considerable uncertainty.
- Allowing different files per recordist gives .859 in 38 groups,
  with 35 above .5. This includes the first test. Across all
  recordings, ranks against alert, mob, rattle and soft song are
  .877, .885, .759 and .821. Against reviewed background it is .979.
- In the separate marked field series, compare begging to other
  sounds by the **same** juvenile across dates. Rank .783 for 11
  birds with all seven territory averages above .5. Restricting to
  the same day leaves six birds, five territories, rank .666, below
  the level baseline of .680. The 0142 Hooded Crow contrasts yield
  just five wins out of eight.

These are related checks on one development idea. The human-label
sample was previously used to evaluate other classifiers. The video
labels were made by one AI reader. Neither a causal mechanism nor a
specific receiver response follows from a ranking. The model can
exploit generic vocal activity, age or recording distance. Matching
strength in the training data also discards many examples. The failure
of that model leaves the useful sound cues unresolved.

Run `run.py` in the BirdNET environment after 0242. The two fitted
contrasts are rebuilt from the local 0239 patches. All rows used by
the code are local. Only aggregate outputs and anonymous ranks remain
here.

**What changed.** Visible behavior can supply useful supervision
without requiring the user to grade calls. Test the association
again on independent cameras, keep other calls in the comparison
and isolate which acoustic properties transfer.
