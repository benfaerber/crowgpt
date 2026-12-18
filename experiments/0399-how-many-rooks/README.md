# 0399 · How many rooks were calling?

Without being told how many names to give, the model recovered
**75 of 177** groups exactly. It still needs a time interval that
the observer marked as containing at least two callers. We trained
the count estimator on 875 development marks and used the ten other
dates only for evaluation. Earlier analyses had already measured
name recognition at known sizes on these dates.

[Plan](PLAN.md) · [Counts and day scores](results.json)
· [Voice model](../0373-third-voice/) · [Familiar groups](../0398-new-combinations/)

| How the size was chosen | Correct size | 2 vs more, balanced | Whole set | Whole set, equal dates | Whole set for ≥3 of 80 |
|---|---:|---:|---:|---:|---:|
| Always two | 97 | 50.0% | 63 | 31.6% | 0 |
| Length and colony | 107 | 69.9% | 66 | 33.0% | 11 |
| Add mixed voice scores | **120** | **77.6%** | 75 | 37.4% | 19 |
| Use single-voice network instead | 110 | 71.9% | 55 | 32.1% | 14 |
| Mixed scores without duration | 117 | 75.3% | 76 | 37.2% | 18 |
| Given the answer on size | 177 | 100% | 98 | 48.9% | 35 |

The full model recovered 37/95 sets in A and 38/82 in B.
Across individual name assignments 80.8% were correct, accounting
for 76.0% of observer-listed participants. A correct set cannot have
any missing or surplus name. Of 50 actual triples the model
called 22 doubles, 24 triples and four quadruples.

Compared with always giving two names, the gain on whole sets
was 5.9 percentage points (paired 95% date interval +1.5 to +11.5).
Compared with duration and colony, the gain was **4.5 points**
(−0.1 to +10.1). That misses the primary criterion. Supplying
voice scores improved the latter comparison on five dates, tied
on four and lost on one. Identification errors and the number of
voices both limit end-to-end success.

Run `run.py` after both 0373 evaluations. The count estimator sees
the sorted six highest activation logits and their five differences,
without identity labels or social links. For each possible size
above two, fit a logistic regression for reaching at least that
number and enforce nonincreasing probabilities. Take the mode and
return that many highest names. We hold predictions fixed and
resample dates within colony. Individual birds recur across dates.
The group marks may include brief sequences of calls. Their number
of names need not be the number of simultaneous sources.

**What changed.** Timing alone sets a strong baseline. Retain it
when asking how many voices contributed. The marked-interval model
makes enough count errors that an unknown-size result needs its own
score beside any result with the count supplied.
