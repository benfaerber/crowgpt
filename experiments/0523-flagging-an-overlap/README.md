# 0523 · Far too many flags

The threshold from 0522 caught **61 of 62** overlaps in
eight other pair recordings and flagged **192 of 333**
single marks. Only 24% of flags corresponded to a
two-bird mark. A single global cutoff failed.

[Plan](PLAN.md) · [Counts by file and length](results.json) · [Two-clip comparison](../0522-microphones-only/README.md)

### From comparison to decision

Flag spatial residuals above .0686043, the midpoint of
the single and double means on 196 matched comparisons.
Use the first four room microphones. Take the union of
exactly two overlapping marks with different named birds
or one isolated mark, requiring 768 samples. Omit larger
connected groups. For the 15-second files keep clean,
consolidated and uncertain-boundary marks from any
channel, ignoring crosstalk and an invalid timestamp.
Run a second analysis restricting to matching body labels.

| Intervals | Hits | False flags | Mean sensitivity | Mean false rate |
|---|---:|---:|---:|---:|
| Eight excerpts | 61/62 | 192/333 | .993 | .625 |
| Matching body channel | 51/52 | 182/312 | .992 | .634 |
| Central 768 samples | 27/62 | 67/333 | .371 | .235 |
| Two continuous recordings | 12/18 | 148/999 | .667 | .149 |
| Clean excerpts by bird | — | 202/383 | — | .533 |

Mean rates weight each recording equally, omitting files
without both classes for sensitivity. For the last line
the units are the 20 selected windows from 0519. The
two long recordings reuse the 0522 overlaps. Among the
eight primary files, within-file AUC averaged .855 for
the spatial residual and .775 for duration alone. With
greedy duration matching inside files, the residual got
46/62 and the first mic level also got 46/62. With the
fixed central cut the mean AUC fell to .573. A merged
interval can be long or contain distinct onsets and
offsets even when only briefly shared.

### A recording effect

The eight false-flag counts ranged from 4/56 to 32/35.
In the 0519 excerpts the first seven pairs account for
all 202 false alarms. The last three contributed none
among 122 eligible marks. The sets differ in recording
setup as well as in animals. This is a serious obstacle
to transferring a threshold. None of these tests includes
unmarked background, and some apparent false flags could
reflect noise or additional unmarked singing.

Run `python run.py` with the packages of 0518, its files
and the 0516 and 0519 inputs. Each record's `hits` array
orders the matched wins by duration, residual, entropy
and level.

**What changed.** Reject the .0686 cutoff. Compare within
recording and account for duration before interpreting
spatial variation as a second voice.
