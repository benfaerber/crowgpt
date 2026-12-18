# 0437 · Can three crows tell us which group member was absent?

**The same three birds called more when the highest-ranked bird
was away in all six trials. They did so in none of five trials
when the third-ranked bird was away.** This uses counts of
sequential *ka* calls. The published experiment already established
a rank-dependent change, especially in the second-ranked male.
Here we ask what a reader of the counts could infer about the
group, without seeing the missing bird or using either candidate's
voice. These are two captive flocks, six contributing birds and
a retrospective comparison. They do not tell us what a call means.

[Plan](PLAN.md) · [Tests](results.json) ·
[Independent recount](audit.json) · [Recount code](audit.py)

## The planned test used five paired comparisons

There were five males per flock. In separate trials, either rank
1 or rank 3 was away for 24 hours. Pre-removal, removal and rejoin
were consecutive days, each with three one-hour observation periods.
The two interventions were two weeks apart, with order randomized
and counterbalanced as far as possible. One trial did not occur.
The unit here is a **count of sequences**, with gaps over a second
starting a separate sequence, rather than the number of notes.

Only count ranks 2, 4 and 5, the same three individuals present
during both types of removal. For each month and group with both
interventions, assign the **larger increase** from its own baseline
to the absence of rank 1. No individual baseline model or tuning.
A tie would get half credit. **Five of five** assignments were
right. All five were right even using just the removal counts.

| Flock and month | Rank 1 away, before → during → after | Rank 3 away, before → during → after | Difference of increases |
|---|---:|---:|---:|
| A, July | 1 → 337 → 47 | 31 → 2 → 2 | +365 |
| A, November | 3 → 49 → 2 | No trial | — |
| A, January | 4 → 106 → 1 | 0 → 0 → 0 | +102 |
| B, July | 0 → 2 → 0 | 0 → 0 → 5 | +2 |
| B, November | 2 → 95 → 10 | 5 → 2 → 0 | +96 |
| B, January | 17 → 30 → 1 | 30 → 28 → 36 | +15 |

Of 32 assignments swapping labels separately in each paired
group-month, one achieves this score. Swapping **entire groups**
instead leaves only four assignments, one as high (p = .25).
Counterbalancing and reuse of subjects make the first reference
optimistic. The order of individual trials is unavailable here.
This cannot be treated as 11 independent confirmations or as a
new randomized test.

* With rank 2 alone the paired rule still scored 5/5. With just
  ranks 4 and 5 it scored 4.5/5, including one tie.
* Using the pre-removal counts alone scored 1.5/5. Log changes
  with a unit pseudocount, or the **drop on return**, gave 5/5.
* The second-ranked bird had the largest increase
  among the three in all five matched rank-1 absences. In the
  unpaired trial it was rank 4. These are group-specific
  records of behavior, with no ordering of calls within a day.

## A simpler observation after seeing the results

Use only **one trial**, without a competing intervention, and
call it a rank-1 absence if the sum rose strictly from the day
before. All six rank-1 absences show an increase followed by a
decrease. In the rank-3 absences three totals decreased and two
stayed at zero. This **11/11** rule emerged when inspecting the
paired data. It was not the preselected criterion.

| Whose calls count | Rises with rank 1 away | Rises with rank 3 away | Right of 11 |
|---|---:|---:|---:|
| **2, 4, 5** | 6 | 0 | **11** |
| 2 alone | 6 | 3 | 8 |
| 4 alone | 3 | 1 | 7 |
| 5 alone | 3 | 0 | 8 |
| 2 and 4 | 6 | 2 | 9 |
| 2 and 5 | 6 | 1 | 10 |
| 4 and 5 | 3 | 0 | 8 |
| All four listed birds in each condition | 6 | 2 | 9 |

The second-ranked individual increased calling three times when
rank 3 was away. Each time, ranks 4 and 5 together fell enough to
offset that increase. Their joint count carries information that
a simple rank-2 increase misses in these records. In the final row
the four are the ones **listed even before and after** the absence.
It still requires knowing which bird to leave out. A microphone
counting every sound in the enclosure cannot use this design.

## Cross-checks and limits

The call tables total 863 and 350, as reported. A second
calculation in an in-memory database ignored rank when finding
the three individuals who appear under both treatments. It
reproduced all 33 session totals and the five paired contrasts.

For each social behavior the 792 rows include 396 structural
zeroes for self or impossible directions. After checking them,
compare only events directed among the three remaining subjects.
The larger increase picked rank 1 in 2.5/5 comparisons for
allopreening and 1/5 for aggression. **The aggression totals
do not reconcile.** The verified file sums to 466 and 468 even
before restricting it to those three, versus 608 and 1,137 in
the article. The allopreening totals of 150 and 56 agree. We
cannot determine the reason for the aggression difference, so
avoid a claim comparing its strength with calling.

With the three tables present, run `python run.py`, then
`python audit.py`. Both need only the standard library.

## What changed

Track the **same other callers** across social changes and retain
the pre-change baseline. Keep the strict increase as a testable
rule for a new flock. A single count above either zero baseline
in two control trials could reverse their classification. Do
not deploy this as a general dominance or absence detector.
