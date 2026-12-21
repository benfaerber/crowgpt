# 0139 · Separating the caller from the label

**A single Xeno-canto observer contributed an unusually useful named-bird
series.** The old conclusion from field-only clustering in 0017 still
applies to those field data. This series adds direct named examples elsewhere.

[Plan](PLAN.md) · [Results](results.json) · [Reproduction](../0146-field-check/FINDINGS.md)

Of 3,179 Hooded Crow recordings by the most prolific observer, 363 matched a
strict singular named-caller and category sentence with concordant sex.
One exact audio duplicate left 362 clips of 14 birds on 175 dates. The
parser normalizes two spelling variants. A name in prose is an observer
attribution, with no per-frame verification here. The records are strongly
selected and repeated birds share sites.

## What the four labels measure

| Observer term | Detected count most often associated with it | Agreement |
|---|---:|---:|
| Attention | 2 | 60/61 |
| Contact | 3 | 132/138 |
| Appropriation | 4 | 113/116 |
| Reporting | 5 | 45/47 |

Learn from 237 clips of Necklace and Half Dome. On 96 clips of 12 other
birds over 69 dates absent from training, count alone and combined features
each got 90 right, with 94.7% macro recall (90.0–97.9% over dates).
The first loud patch of the first event gave 28.6% (20.3–38.5%), pooled
voice 24.2%, quiet audio 27.6%. Chance macro recall is 25%. Reversing the
bird groups gave count alone 98.0%. This is consistent with a counting
convention. The observer could have used the audio to assign the label.

## What the voice measures

The acoustic descriptor summarizes the spectral envelope and autocorrelation
of a fixed 112 ms high-energy patch per event, then takes the median over
events. A balanced logistic model learned the pair from 167 pre-2026
recordings. On 70 later recordings across 33 dates, it got 38/40 Necklace
and 15/30 Half Dome correct. Balanced accuracy was **72.5%** (62.0–84.2%).
Quiet audio scored 59.6%, metadata 46.2% and the call category 52.5%.
Omitting the test category in training gave 69.2%. Intervals use 5,000
Bayesian bootstrap draws over dates. The birds are of opposite sexes.
Transferring the pair classifier to sex in other named birds yielded 63.9%.

At the most common other site and recorder combination, compare one bird
with two examples on different dates matched on sex and category. One
reference is the same bird. Use one clip per day per stratum. Standardize
features on the original pair. Voice distance wins **62.4%** averaged
over 74 queries, 58.7% weighting eight birds equally. Quiet audio wins
55.0% per query, rhythm 55.8%. A name shuffle within sex and category
gives p=.0002 for voice under date exchangeability. Date trends, territories
and individual attendance could violate this. The 2,164 overlapping triplets
are heavily dependent. Per-bird voice scores range from 29% to 78%.

## What changed

Use this named set for caller experiments with positive and negative controls.
Stop treating these four category names as behavioral ground truth. Test
multi-bird exchanges separately in 0140.
