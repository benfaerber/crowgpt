# 0440 · When one miscount changes a crow result

Two of the 11 correct decisions in [0437](../0437-three-crows/README.md)
depend on exact silence from the three selected callers. One
extra count on the removal day flips either decision. Counting
**every bird** on that day still gives four of the five paired
assignments. These checks describe the same trials. They add
no independent birds.

[Plan](PLAN.md) · [Full sensitivity table](results.json)

## What the microphone would miss

0437 counted ranks 2, 4 and 5. Its rule is to select rank 1 as
the missing bird when the number of call sequences increases
strictly over baseline. A change of +2 requires two errors to
reach zero. A change of −2 requires three to rise above zero.
A tie requires just one. Here is the number of decisions whose
sign relative to the decision boundary cannot change given a
budget of insertions and deletions per trial, allocated in any
way across the two days. A paired assignment stays certain only
when the difference exceeds **twice** the error budget.

| Errors allowed per trial | Rank 1 stays correct / 6 | Rank 3 stays correct / 5 | Paired stays strictly correct / 5 |
|---:|---:|---:|---:|
| 0 | 6 | 5 | 5 |
| 1 | 6 | 3 | 4 |
| 2 | 5 | 3 | 4 |
| 5 | 5 | 1 | 4 |
| 10 | 5 | 1 | 3 |
| 20 | 4 | 1 | 3 |

The four birds actually there on the removal days give paired
differences of **+316, +123, −6, +57 and +3** (A July, A January,
B July, B November, B January). This requires neither a baseline
nor a named caller, but still requires knowing that the two
days are one of each removal. The signal reverses in B July.

The four birds listed on the **previous** day omit the individual
that will be away, even though it was present. The complete flock
change equals the four listed birds' change **minus** that
unreported previous-day count. Three trials, all rank 3, must
therefore be classified correctly because the four-bird change
is nonpositive. In every other trial a sufficiently large
unreported count could reverse the classification. Without
further constraints, anywhere from **3 to 11 correct** is
compatible with the records. A baseline from all five birds
cannot be scored.

## What happens with random measurement errors?

These are calculations under assumptions, **not measured detector
performance**. For each bird-day count we sum independent
Bernoulli detections. We optionally include sequences from the
fourth *listed* bird with the given probability, and add
independent Poisson errors with the given mean per observed day.
One sequence is the unit. Days and trials are independent in the
model. Discrete convolution accounts for ties and discards less
than 1e−13 of the extra-count probability per day.

| Retained before / during | Fourth included | Mean extras | Mean right | All 11 right | All 5 paired strictly right |
|---|---:|---:|---:|---:|---:|
| 90% / 90% | 0 | 0 | 98.5% | 83.8% | 99.0% |
| 50% / 50% | 0 | 0 | 93.7% | 44.1% | 68.6% |
| 75% / 100% | 0 | 0 | 90.9% | 1.0% | 100.0%* |
| 100% / 75% | 0 | 0 | 99.2% | 91.7% | 93.8% |
| 100% / 100% | 5% | 0 | 94.6% | 50.4% | 93.1% |
| 100% / 100% | 0 | 1 | 92.1% | 35.5% | 78.2% |
| 80% / 80% | 5% | .1 | 90.2% | 28.6% | 81.6% |

\* Rounded, slightly below 100%. Removing one caller completely
also matters. Omitting ranks 2, 4 or 5 gives 8, 10 or 9 of 11
correct, respectively. The error model cannot represent missing
whole bouts or any systematic change in social behavior.

Run `python run.py` with NumPy, SciPy and the 0437 inputs.
The code checks all 33 day totals and the separate fourth
caller against the independent audit before applying any errors.

## What changed

Keep the paired contrast as the more defensible target for this
design. Track whether the same callers were observable on both
days. Mark ties as inconclusive when even one false detection
is plausible. No wild or unmarked flock accuracy follows.
