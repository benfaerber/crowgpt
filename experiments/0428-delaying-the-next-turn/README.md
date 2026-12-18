# 0428 · A new voice predicts a short pause in a second group

When a partner started 2–5 seconds after a marmoset finished,
that animal started again in the next five seconds in **15.36%**
of exchanges. At comparable moments before a partner had started,
the rate was **23.14%**. By ten seconds the rates were **45.18%
and 45.91%**. Eighteen of 21 animals showed the early dip, two
the opposite and one a tie. The planned criterion passed.

[Plan](PLAN.md) · [Results and half-second curves](results.json)
· [Second recount](audit.json) · [First group](../0427-around-the-final-pulse/)

## Ask the same question of several kinds of recordings

For each focal animal A, wait for its call to end. B begins
2–5 s later, with no other starts in between. Record whether A
starts again within five and ten seconds of B's **onset**.
Compare with moments at exactly the same lag after other A
calls, with no other start yet. Require the same recording,
A's call duration within 300 ms, 20–300 s separation and full
follow-up. Retain later starts by either animal on both sides.
Average comparisons per case, cases per A and animals equally,
requiring ten cases per focal animal.

| Exchanges | Units | Matched cases | 5 s difference | 10 s difference |
|---|---:|---:|---:|---:|
| **Separate set of pairs** | **21** | **963** | **−7.79 pp** | **−0.73 pp** |
| Solo tracks paired across days | 27 | 9,628 | +0.77 pp | +0.16 pp |
| Siblings from the family study | 10 | 3,691 | −2.06 pp | −0.99 pp |
| Parent in each twin cohort | 10 roles | 4,029 | −4.86 pp | +0.02 pp |

The parent row weights adult roles within cohorts. The two
parental pairs recur. The −6.47 points in 0427 used equal
**youngster** weights. Both family rows retain pulse matching.
Five of ten siblings showed the early dip. Weighting every
episode equally changes the sibling result to **+1.84 points**.
There is little evidence for the same effect in siblings.

## How long does it last?

Cumulative probability that A starts again, counting from B's
onset, in the separate set of pairs. At the matched point B has
yet to start but may do so later.

| Time | Real | Matched | Difference |
|---|---:|---:|---:|
| 0.5 s | 1.17% | 2.63% | −1.46 pp |
| 2 s | 1.92% | 8.81% | −6.90 pp |
| 5 s | 15.36% | 23.14% | −7.79 pp |
| 7.5 s | 34.28% | 34.82% | −0.53 pp |
| 10 s | 45.18% | 45.91% | −0.73 pp |

* 107 recordings of 40 individuals yielded 1,025 matched cases.
  The main estimate uses 963 from 73 recordings with 7,807
  comparisons. Including everyone with any match gives −7.43
  points at five and −4.32 at ten across 35 animals. Requiring
  20 leaves 14 animals at −10.00 and −2.66. Weighting the 1,025
  episodes equally gives −9.82 and −1.74. Removing any single
  animal from **either role** and refiltering gives −9.28 to
  −6.91 and −2.36 to +1.05.
* The early change is −7.61 after matching preceding history,
  −8.70 or −6.85 at 150 or 600 ms duration tolerance, and −8.16
  matching positive pulse counts in tracks with equal label
  and call totals. That count agreement does not guarantee
  aligned labels. For an earlier B start in 0–2 s the difference
  is only −1.30. A may rarely be ready to start again then.
* In a central window with comparable shift coverage the result
  is −7.13. Translating B by ±20, 40 or 60 s gives changes from
  −2.60 to +2.32. Combining the 76 solo recordings across
  animals and days gave 5,302 ordered schedules. Reuse of these
  recordings and shifts makes independent-trial tests misleading.

## Check both clocks

Use the 0420 and 0421 inputs. In the first nominal 30 minutes
there are 11,446 paired marks. One session contains later calls.
Dropping it entirely leaves the main result unchanged. One
recording is silent and another 22 have their last start before
minute 29. In the solo data 4 of 3,232 marks have ambiguous
onsets, and there are 25 adjacent same-track overlaps. Keep
ambiguous marks as blockers. Run `run.py` then `interval_check.py`.
The latter uses a separate table of 11,450 calls, reconstructs
frame times and checks the lag and **every** comparison delay
in all 1,025 matched cases. The full curves agree within 1e−12.

Avoidance of overlap and a pause after one's own call were already
reported for this population. This comparison quantifies how the
partner's timing predicts a temporary dip conditional on the
focal animal's recent call. It cannot distinguish postponement
of specific calls from changes in activity or detectability.
Speech-like planning and intention cannot be read from it.

**What changed.** Carry the onset and the full response curve
into a test of the partner's duration. A ten-second count alone
would hide much of the short pause.
