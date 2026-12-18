# 0430 · Recognizing a jackdaw across recordings

**Identity generalized to another recording group for harmonic
calls. Changing the call variant broke that result.** The original
study showed identity *within* the two variants. This exercise makes
the enrollment conditions different from the test conditions.
These are tight, previously filtered clips from nine male jackdaws
foraging in one population. A T code only establishes a group in
the filenames. There is no verified date separation here.

## What the model got right

In the [primary comparison](PLAN.md), give the unchanged
[0343 classifier](../0343-voice-check/voice.py) 145 harmonic calls of
six birds from T5. On 125 harmonic calls in T6 it identified **97**
correctly, 77.6% by call and **64.3%** giving each bird equal weight.
Chance with six candidates is 16.7%. Of all 720 ways to assign
the six test identities to the six training identities, only the
actual assignment gave as high an equal-bird score. This is a test
of correspondence conditional on exchangeable identities, not
125 independent replications. It clears both planned criteria.

| Anonymous bird | 2 | 3 | 4 | 5 | 6 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T5 examples | 32 | 31 | 9 | 9 | 55 | 9 |
| Correct in T6 | 1/2 | 30/30 | 0/7 | 17/33 | 22/25 | 27/28 |
| Correct in T5 after training on T6 | 0/32 | 31/31 | 0/9 | 8/9 | 28/55 | 9/9 |

The model combined a pretrained sound representation and relative
energy in 96 frequency bands. Training statistics alone set each
block's scale. Logistic regression used inverse square-root class
weights. An easier random five-fold split mixing T5 and T6 gave
89.0% per bird on these same calls.

| Input | T5 → T6 | T6 → T5 |
| --- | ---: | ---: |
| Both blocks | 64.3% | 56.6% |
| Spectrum | 69.6% | 58.9% |
| Sound representation | 55.8% | 62.5% |
| First 75 ms, both blocks | 54.4% | 56.8% |
| Last 75 ms, both blocks | 62.1% | 57.2% |
| Length only | 38.0% | 37.8% |
| Level only | 24.6% | 26.9% |
| Low frequencies only, up to 248 Hz | 11.5% | 14.4% |
| 15 supplied acoustic measures | 54.5% | 65.6% |

When told which test calls belonged together, averaging the model
probabilities put the right name first for 5/6 birds. Requiring each
name exactly once gave 6/6. These scores require information unavailable
for ordinary recordings. Reverse transfer gave 4/6 either way.

A harder enrollment test allows every bird recorded elsewhere in
the reference set, even those absent in the test. Holding out each
T group in turn gave 53.9%, 64.8% and 45.8% among enrolled birds.
One additional bird produced 73 of 94 harmonic T7 calls and had
no other T. Counting that bird as a miss leaves **9 of 94** correct.

## When the variant changes

Enroll eight birds with harmonic calls in T6 or T7. Compare both
variants in T5 from the **same four birds** that produced both
there. The equal-bird score went from **47.1%** on 151 harmonic
calls to **2.7%** on 48 noisy calls. Hits by bird were 0/9, 1/16,
0/1 and 1/22. The other 19 noisy calls have no possible match.
All four noisy bundles were attributed to the **same wrong bird**.
Forcing a choice among the correct four candidates raised the score
to 33.8% with hits of 3/9, 1/16, 0/1 and 21/22. Just two of the
24 assignments did at least that well. Training within T5 using
all seven birds with harmonic calls still gave only 5.7%.

Those errors do not establish that identity disappears. With
eight choices, the true label still outranked 61.4% of alternatives
on average for noisy calls. Restricting the model to the four
candidates and forcing distinct assignments to four known bundles
recovered all four correspondences. This small, secondary result
motivates testing for relative identity cues that survive a
systematic shift between variants.

## Audit and reproduction

The two label tables agree for all 464 clips. The filename form
codes split 214/183 among harmonic and 3/64 among noisy calls.
Using them as the categories would change the question. All 67
noisy clips come from **T5**. Recording conditions, positioning
and noise reduction could leave signatures shared within a group.
There is too little surrounding audio to test the background as in
0343. No available comparison demonstrates what the birds hear.

The [audit](audit.json) checks the local archive digest, extracted
bytes, two tables, 48 kHz mono format and 464 distinct nonconstant
waveforms, 104–239 ms. Largest absolute normalized correlation over
all shifts and 107,416 pairs was 0.697 using full-clip energies.
That checks for copies, while still allowing shared backgrounds
and repeat calls from one bout.

With the local corpus and representation environment, run
`python prepare.py`, then `python run.py` from here. [Results](results.json)
include all alternatives, per-bird counts and assignment controls.
Only call-level labels and waveform features entered the fits.
No filename, session information or test-set normalization was used
as a predictor.

## What changed

Retain a separate score for the jump between variants in any caller
benchmark. High within-variant performance can hide consistent
misidentification of the same individuals. No live recognizer changed.
