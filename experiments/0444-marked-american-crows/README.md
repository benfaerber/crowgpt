# 0444 · Can we recognize a young American crow on another day?

**The model failed the [planned test](PLAN.md).** A later
begging call outranked a same-sex territorial neighbor in
**35.3%** of comparisons after weighting. Chance is 50%.
Only eight young crows in four territories qualified. The
amount of material available for each bird matters a great deal.

## What the archive allows

Start with the [0236](../0236-marked-american-crows/README.md)
attributions. Verify the decoded hashes, catalog fields and
single annotations of 471 recordings. The sex, territory and
stage of each bird stay constant. All the young have the birth
year of the recording. This leaves 225 begging recordings from
24 young birds on 16 days and 175 ordinary calls from 16 older
birds on 20 days. A different adult-caw study of this population
had evidence for individual differences across bouts. This test
requires a match on another date, including a challenge within
the same territory.

Choose one high-energy 450 ms excerpt per recording using
[0237](../0237-begging-within-bird/README.md). Train the
[0343](../0343-voice-check/README.md) classifier on every bird
of that age and call type on one day. Compare the score of the
returning bird with each earlier rival, ties half. Average
over rivals and files, then date pairs for the same bird,
then birds per territory, then territories. Each day pair
is in forward order unless indicated. A recording may be
tested once for each qualifying earlier date.

| Same sex and territory | Juvenile begs | Adult ordinary calls |
|---|---:|---:|
| Territories, birds, bird × date pairs | 4, 8, 17 | 2, 6, 12 |
| Unique test files, appearances | 65, 74 | 23, 28 |
| **Mean rank against a rival** | **35.3%** | **48.2%** |
| First among matched birds (uniform baseline) | 33.2% (48.6%) | 48.2% (50%) |
| Raw first among all enrolled (expected count) | 26/74 (14.5) | 16/28 (8.8) |
| Assignments at least as good | 2,656/3,072 | 24/32 |
| Territory sign checks at least as good | 15/16 | 4/4 |

Reassign whole sets of recordings between names within date,
sex and territory. Use each assignment consistently wherever
the day reappears. One-sided, all arrangements including the
original. This treats the labels within each block as
exchangeable. Birds and locations recur. Juvenile territory
means were 52.8%, 41.7%, 46.8% and zero. The raw first-choice
counts give more weight to frequently recorded birds and
include easy choices against other territories.

## Why that result is fragile

| Comparison or input | Juvenile | Adult |
|---|---:|---:|
| Any earlier rival | 62.1% | 44.7% |
| Same sex | 60.8% | 52.2% |
| Same territory | 45.1% | 50.6% |
| Both plus same site | 39.2% | 25.0% |
| Both plus same site, remove repeated index values | 36.1% | 45.0% |
| Both and both birds heard on both dates | 50.0% | 50.0% |
| Swap dates | 65.6% | 47.5% |
| First reference file per bird in catalog order | 67.9% | 56.4% |
| All references, first test file per bird | 28.5% | 60.7% |
| Embedding alone | 48.1% | 61.6% |
| Spectrum alone | 38.8% | 48.2% |
| Quieter excerpt | 35.0% | 64.7% |
| Separate excerpts only, loud / quiet | 60.7% / 44.9% | 53.0% / 53.6% |
| File duration alone | 31.6% | 35.4% |
| Number of references alone, post hoc | 36.1% | 55.4% |

Broadening the rival pool also changes which birds qualify.
The first-reference check retains the original eight young birds.
A post-hoc label test on that variant gave 384/3,072, p = .125.
Catalog order need not be recording order. The model's weight
per class grows as the square root of its example count. Which
bird has more examples varies from one day to another, as can
its distance to the microphone. The quieter patch may contain
the very same call. A file-level annotation does not guarantee
the high-energy part features the marked individual. No outcome
here establishes how birds recognize each other.

[Audit](audit.json) · [Results and sample sizes](results.json)

With 0236, the local corpus and the BirdNET environment, run
`python marked_audio.py`, then `python run.py` in this directory.
The first step checks the labels and saves features locally.

**What changed.** Keep individual names off new field clips.
[0445](../0445-follow-the-voice/PLAN.md) tests the choice of
one reference per bird without favoring catalog order.
