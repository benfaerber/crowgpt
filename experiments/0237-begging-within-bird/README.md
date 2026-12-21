# 0237 · Can a call distinguish begging from other juvenile sounds?

**Yes in the marked series. Transfer is uncertain.** On the six
bird-days with both labels, a model trained only on other territories
and other dates ranked a begging excerpt above the same bird's other
sounds **98.2%** of the time when averaged by territory. The comparable
0110 archive score gave 62.4%. Just five territories contribute to this
test. One territory supplied two of the six birds.

[Design](PLAN.md) · [Results](results.json) · [Sample](../0236-marked-american-crows/README.md)

## A more informative negative example

Use 225 begging recordings and 69 other sounds (20 calls, 44 miscellaneous
and five subsongs) from 25 juvenile American Crow codes. For each territory
hold out all its files, and remove every date on which any of its birds,
including adults, occurred. Fit a balanced logistic regression with
C = 0.01 on standardized BirdNET embeddings. The model sees one
450 ms excerpt per file. No clip duration, sex, ID, number of calls
or dates enter the features. BirdNET itself is pretrained.

Choose maximum energy in the 500–4,500 Hz band on a 50 ms grid, with
up to 250 ms of edge protection. Taper, normalize, and place one copy
in the middle of each of three seconds. The earlier 0110 adult-and-young
context classifier was originally trained on means across entire
recordings. It sees the same isolated excerpts in this comparison, a
change in its input distribution. The new model also changes the
training data and regularization. This is not an isolated test of
which training choice mattered.

| Matches within | Birds | Beg / other | Earlier score | New score | Quieter patch model | Level |
|---|---:|---:|---:|---:|---:|---:|
| Bird and date | 6 | 32 / 44 | .624 | .982 | .668 | .680 |
| Bird and date, nonoverlapping controls | 6 | 26 / 39 | .533 | .968 | .612 | .656 |
| Bird, allow different dates | 11 | 92 / 68 | .728 | .976 | .752 | .557 |
| Bird, only explicit babble as alternative | 8 | 75 / 48 | .688 | .965 | .746 | .651 |
| Bird, only ordinary calls as alternative | 6 | 36 / 20 | .670 | .982 | .733 | .650 |

Rank all cross-label pairs within each cell. Average cells within bird
and birds within territory, equally at each step. Ties count half.
The quieter control learns from the 20th percentile patch with the
same procedure. It can contain real calls, especially in short files.
Its performance also shows that recording or selection effects are
plausible. Duration alone in the opposite direction gives .764 on
the first row. File end points were chosen by a person.

## A check on another species

Apply both fits to the same 0142 loud excerpts. Comparing the mean score
for begging versus foraging on shared dates with the same site and
equipment, the new model won only **4/8** Hooded Crow comparisons
against **7/8** for the old model. The juvenile-only subset was 4/7
versus 7/7. There is no evidence of a general improvement there.

The annotated sound itself may have determined the label. A within-bird
result rules out a pure age or identity shortcut in those comparisons.
It does not show that a particular bird wants food, expects a response
or will be fed. Test observable gestures and timing independently.

Run 0236 first. In this directory use the representation BirdNET
environment for `python patches.py` and `python run.py`. The transfer
check reads the local 0142 feature cache. Use one BLAS thread.

**What changed.** Carry two frozen American Crow scores forward for
a silent behavior test. Keep the original analyzer unchanged.
