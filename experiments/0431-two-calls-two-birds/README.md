# 0431 · Which jackdaw made which of two calls?

**The change of call variant still defeats the model.** With
two possible names given, the model assigned two noisy calls to
the correct birds **53.5%** of the time. Chance is 50%. Eleven of
the 24 ways to connect the four test birds to their reference
identities did at least this well. The [planned](PLAN.md) test
failed. One bird had only a single example. All three comparisons
involving that bird went the wrong way.

## A way to cancel a systematic error

Use the [0430](../0430-contact-across-recordings/README.md)
classifier trained on harmonic recordings from eight birds
in T6 and T7. Consider two noisy T5 calls known to come from
two different birds, i and j. Give i to the call with larger
log odds for i over j and give the other call to j. A constant
preference for one of the birds cancels. The model doesn't
get any noisy examples in training. This gives it the two
possible identities in advance, a much easier question than
open identification.

| Pair | Combinations | Correct assignment | Lengths within 5 ms |
|---|---:|---:|---:|
| 1 and 2 | 144 | 86.8% | 40/47 |
| 1 and 3 | 9 | 44.4% | 3/4 |
| 1 and 6 | 198 | 92.9% | 48/54 |
| 2 and 3 | 16 | 12.5% | 0/5 |
| 2 and 6 | 352 | 61.6% | 53/82 |
| 3 and 6 | 22 | 22.7% | 4/7 |

Weight the six rows equally. All 741 comparisons come from the
same 48 calls. Requiring duration differences of at most 5, 10 or
20 ms gave 61.8%, 54.9% and 54.2%. Restricting the analysis to
the three birds with multiple noisy clips gave 80.5%, or 79.5%
within 5 ms. Those birds have **six** possible label assignments,
so even a unique first place only gives p = 1/6. The result is
particularly dependent on bird 1.

## Positive controls

| Reference → test | Birds | Independent choices¹ | Joint assignment | Length alone, joint | As high under reassignment |
|---|---:|---:|---:|---:|---:|
| Harmonic T6/7 → noisy T5 | 4 | 56.6% | 53.5% | 41.7% | 11/24 |
| Harmonic T5 → noisy T5 | 4 | 55.1% | 65.2% | 61.7% | 6/24 |
| Harmonic T6/7 → harmonic T5 | 4 | 68.3% | 80.4% | 74.2% | 2/24 |
| Harmonic T5 → harmonic T6 | 6 | 86.8% | 93.3% | 85.0% | 1/720 |

¹ Accuracy per call given the same two names, without forcing
distinct choices. Joint accuracy scores the entire assignment.
A five-millisecond duration limit on the final row still gave
91.8% compared to 66.0% on duration alone, across 11 of 15
pairs. When given whole bundles for the four noisy birds,
maximizing the sum of mean log probabilities gave just 1/4.
The promising 4/4 of 0430 depended on the smaller reference
set and a different way of averaging the evidence.

Run `python run.py` here after 0430. [All scores](results.json)
include the other input blocks, individual comparisons on the
main model and permutation ranks. No tuning followed the primary
test. Neither this comparison nor its duration controls isolate
the biology of a changing call from the recording setting.

## What changed

Keep the four-bird failure alongside the three-bird sensitivity
check. Relative evidence helps in the harmonic test. A rule that
works across variants needs more birds recorded making both.
