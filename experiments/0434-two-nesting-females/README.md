# 0434 · Two female rooks in a rapid exchange

In one selected run of 18 calls a winter-trained voice model
put **all nine calls of one bird above all nine of the other**
on a relative scale. Yet its independent choices got only **12
of 18** names right. Our primary model, trained on other nesting
days, put the calls in the right relative order in 70 of 81
comparisons and got **10 of 18** independent choices right. It
missed the required 75% independent accuracy. This supports
two distinguishable sounds in an unusual passage. It cannot
verify all the identities, or show that one bird answered the
other.

[Plan](PLAN.md) · [Audio and timing checks](diagnostics.json) ·
[Predictions, including errors](results.json)

## Why this passage?

In [0433](../0433-around-the-nest-call/README.md), 130 seconds
in a single recording contributed 23 of the 49 close mate
combinations in colony B. It was the pair of females. Between
3592 and 3607 seconds there are 18 consecutive labels with no
intervening label. The first start to last finish spans 13.66 s.
We chose this passage for its striking alternation **after**
reading the annotations. Below, 0 and 1 denote the two identities.
Each position is one labeled call in chronological order.

```
Observer                100101010101101010
Other nesting days      000000000000000010
Winter                  000100000000001010
Local acoustic groups   100101010101101000
```

The observer marked 15 switches in 17 transitions. Of the 48,620
orders containing nine of each, 146 have that many switches or
more. This cannot be read as a p-value for the existence of
alternation. The passage was selected for it.

## What the models knew

Use all four candidate female voices from **other dates**.
The nesting classifier enrolled on 160 calls in four files,
the winter classifier on 208 calls. No target identities,
neighboring sounds or timing enter the fit. Use the observer's
boundaries, compute log odds for 1 relative to 0, and ask
two questions.

1. Given the two names, did a **single call** favor its own?
2. For one call of each female, did the **higher score** belong
   to 1? This is equivalent to a joint assignment assuming we
   already know one of each bird was recorded.

| Reference and input | Single, of 18 | Joint, of 81 | Single, full episode | Joint, full episode |
|---|---:|---:|---:|---:|
| Nest, combined | 10 | 70 | 50/69 | 89.7% |
| Nest, duration | 7 | 38 | 44/69 | 64.3% |
| Nest, level and channel | 9 | 24 | 49/69 | 39.0% |
| Nest, spectrum | 12 | 76 | 52/69 | 89.5% |
| Nest, embedding | 10 | 54 | 49/69 | 84.1% |
| Nest, first channel | 14 | 75 | 57/69 | 92.0% |
| Nest, second channel | 13 | 75 | 53/69 | 91.6% |
| Nest, middle 200 ms | 11 | 65 | 51/68 | 90.7% |
| Winter, combined | 12 | 81 | 35/69 | 95.8% |
| Winter, spectrum | 13 | 81 | 40/69 | 97.4% |
| Winter, middle 200 ms | 15 | 81 | 53/68 | 94.2% |

In the winter comparison, the largest log odds for 0-labeled
calls was −5.24 and the smallest for 1-labeled calls was −2.16.
The usual decision at zero gets six calls of 1 wrong. A threshold
drawn *after* seeing the labels could separate them. Allowing
all four names gives 9/18 right for the nesting model and 7/18
for winter. All 81 joint decisions reuse the same 18 calls of
one pair. In the full episode there are 20 and 49 calls.

The three conflicting labels in B precede the run. The general
annotations give all three to 0, the nest annotations to 1.
Restricted to this pair, the nesting model sides with the general
labels twice and the winter model three times. With all four
names allowed, both models fail to select 0 on all three.
These examples remain unresolved.

## Separate microphones and separate groups

Grouping the 18 sounds into two clusters without identity
training reproduces **17/18** labels after choosing the better
of two name assignments. Waveform hashes determined input order.
Duration alone gives 12/18, channel and level 13/18. The two
microphones separately give 16 and 17 matches. Repeat on the
whole episode and the same combined procedure gives **40/69**,
below always picking the majority (49/69).

All 18 delay measurements passed the split-half check.
At 48 kHz the interchannel lag ranges were −97 to −84 and
−94 to −68 samples, with extensive overlap. Both identities
were louder on microphone two. The physical locations are not
clearly separable from those measurements.

## Impact on the original colony score

| What is omitted in B | Close mate combinations | Mate beats same-sex rival | Mate first among all |
|---|---:|---:|---:|
| Nothing | 49 | 100% | 3/4 |
| 15 s | 35 | 100% | 3/4 |
| 130 s | 26 | 50% | 1/4 |

The last comparison removes all 71 named calls from those
seconds, including two outside this pair. A coincidence can
contribute to more than one combination. The strongest colony
score depends on a short episode, even where its center has
credible acoustic structure.

Run `python run.py` in the BirdNET environment after preparing
[0432](../0432-winter-to-the-nest/README.md). Use
`python run.py --diagnostics` for the target alone.

## What changed

Preserve the example as a test case where relative acoustic
order is more useful than independent naming. Keep separate
the evidence for two sounds, for their names, and for the
social relationship. The selection prevents estimating how often
wild birds or other pairs do this.
