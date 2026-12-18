# 0424 · Most of the early silence is predictable with the clocks apart

**The parent rarely starts again soon after an interruption.**
In the first five seconds after a young marmoset finished calling,
there was a 17.21 percentage point gap between interruptions and
ordinary calls. Moving the entire offspring recording by 15–60 s,
so that the adult could never have heard the interruption at that
instant, produced a **16.05 point gap**. All five cohorts showed
the predicted deficit in the shifted comparison.

[Plan](PLAN.md) · [All scores](results.json) · [Independent recount](audit.json) · [Matched comparison](../0425-same-point-in-the-call/)

## Why a quiet parent is ambiguous

An interruption selects a parent who is already calling. If the
parent tends to pause before calling again, the offspring's start
during the adult's call predicts silence even without any feedback.
Move the offspring and keep the parent fixed. Recompute which
calls interrupt and whether the adult starts again, counting from
the offspring's final pulse. The columns show the mean probability
over ten youngsters, before rounding.

| Adult starts | Ordinary | Interrupted | Shifted ordinary | Shifted interrupted | Gap beyond shift |
|---|---:|---:|---:|---:|---:|
| 0–5 s | 23.46% | 6.25% | 21.99% | 5.94% | −1.17 pp |
| 5–10 s | 20.88% | 25.32% | 19.72% | 30.89% | −6.73 pp |
| 0–10 s | 42.38% | 31.01% | 39.71% | 36.25% | −7.91 pp |

The first five seconds show **slightly more** starts after
actual interruptions than shifted ones (+0.31 points), and
even more after ordinary calls (+1.47). By ten seconds this
changes. Interrupted starts fall 5.24 points below the shifted
level while ordinary starts rise by 2.67. The first two rows
can include the same exchange.

## What survives the comparison?

* Of 33,836 eligible calls, 884 began inside an adult call.
  There were 53 adult returns in the first five seconds after
  interruptions and 7,533 after the other 32,952. By ten
  seconds the totals were 274 and 13,279. These raw totals
  weight the most vocal animals more heavily than the table does.
* For each of 321 recordings, choose independently among 902
  shifts, preserving the offspring's entire sequence and keeping
  starts with a minute of margin and 10 s of follow-up. Count
  strict overlaps through the last adult pulse, including any
  gap, and exclude simultaneous onsets. Time windows include
  the lower bound and exclude the upper. The central 95% of
  9,999 shifted early gaps ran from −17.12 to −14.95 points.
  Two-sided empirical tails for the three rows were .0322, .0002
  and .0002. These assess alignment within these recordings,
  with multiple related tests and only two parental pairs.
* The early residual shrank to −0.37 points when requiring 500 ms
  of elapsed parental calling, −0.74 with code 1 only and −0.90
  in columns 5–9. Counting all parental starts gave −0.95 per
  100 calls. Using the first offspring pulse end gave +2.76.
* Starting the ten seconds at the latest prior adult call's
  **end**, with that end no more than ten seconds before the
  youngster's start and complete follow-up, gave a +0.78 point
  residual. For ordinary calls this can include time before
  the young caller even started. It is a check on clock choice.

**Shifting also changes which calls are selected.** Each shifted
draw averaged 2,852 interruptions, over three times the real
count. It also disrupts any real response to an ordinary call.
A remaining gap cannot by itself show that the parent withheld
a reply. The definitions here are explicit new comparisons.
We lack the original figure's exact inclusion rules.

Run `run.py` and `adult_audit.py` with 0421's local inputs and
Numba. The second path reads the original cells independently,
checks 22,680 adult and 36,749 young calls, and reproduces the
six main counts in each recording at the true clock and six shifts.

**What changed.** Require a baseline conditioned on the parent's
own call. Test the ten-second difference with the same adult at
the same point in other calls before interpreting it as feedback.
