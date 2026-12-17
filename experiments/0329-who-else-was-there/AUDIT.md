# Audit of 0329

**Verdict: weakened.** The answer "not shown" stands and both headline numbers
reproduce exactly. But 77 of the 3,818 complete checklists were labelled "no
raptor" when they listed one. With the labels put right, the planned test
scores 0.548, not 0.587, and no longer reaches 0.58. "Makes an easily heard
difference unlikely" holds only for a difference on about half of raptor
outings or more. Alarm calls on one in ten would have been missed.

Code: `audit_corpus.py`, `audit.py`, `audit_control.py`, `audit_power.py`;
numbers in `audit.json`. None of it imports the author's code. It starts from
the cached windows and checklists, so the sound was not measured again. All of
this was done after the result was known.

## 1. Order of work

Plan committed 20:03:03 on 16 December, scoring code 20:44:19, last checklist
fetched 05:03:57 on the 17th, results 05:04:57. The plan's first part and
`run.py` have not changed since they were committed. 325 of the 4,182
checklists were already on disk when the scoring code was committed. Git
cannot show that nobody opened them, but nothing suggests it.

## 2. The main numbers

| Held-out observers | Author | Audit, same labels | Audit, labels corrected |
|---|---:|---:|---:|
| Short, calls | 0.587 (0.473 to 0.696) | 0.587 (0.474 to 0.701) | 0.548 (0.433 to 0.660) |
| Short, background | 0.537 (0.422 to 0.649) | 0.537 (0.429 to 0.647) | 0.557 (0.448 to 0.664) |
| All complete, calls | 0.527 (0.473 to 0.581) | 0.527 (0.473 to 0.580) | 0.555 (0.503 to 0.606) |
| All complete, background | 0.532 (0.477 to 0.584) | 0.532 (0.479 to 0.585) | 0.525 (0.470 to 0.580) |

Observers: 40 and 197 as published, 43 and 196 corrected.

## 3. Labels

**The main problem.** `taxonomy.json` holds full species only. A checklist that
says "Red-tailed Hawk (Eastern)", "Osprey (carolinensis)", "hawk sp." or
"Sharp-shinned/Cooper's Hawk" uses a code that is not in it, so the raptor was
not seen. 23 such codes occur. They turn 21 of 969 short outings and 77 of
3,818 complete ones from "no raptor" to "raptor". The codes were read from
their pattern and the observers' comments, since no full list is on disk. The
slash code is the least certain, and leaving it out changes nothing (0.551 and
0.556).

| Other label checks | Found |
|---|---|
| Crow count given as "X" or missing | 119, treated as missing, correct |
| Incomplete checklists | 364, left out of both raptor tests, correct |
| Species entered with a count of 0 | 24 checklists, no raptor label depends on one |
| Same outing submitted by two people | None. No group id appears twice |
| Same place and day on both sides of the split | None |
| Same audio uploaded to two checklists | 13 pairs, always one person, 5 with opposite raptor labels. Without them 0.549 and 0.555 |
| Short outings with no distance | 586, nearly all stationary counts, so 0 km is right |

## 4. Is the corrected 0.555 a finding?

No, though its interval leaves out chance. It is one split of the observers.

| Labels corrected | Short | All complete |
|---|---:|---:|
| 100 other half splits, calls, median (5th to 95th) | 0.523 (0.449 to 0.614) | 0.522 (0.485 to 0.560) |
| Same, background | 0.493 | 0.538 |
| Every observer scored in turn, calls, median of 100 | 0.523 (0.443 to 0.604), 88 people | 0.528 (0.490 to 0.565), 388 people |
| Same, background | 0.499 | 0.538 |
| Splits that meet the planned bar | 9% | 0% |

- Labels shuffled inside observers 100 times: the published split gives
  p = 0.22 for short outings and 0.04 for all. The margin over background gives
  0.64 and 0.23.
- Circumstances removed from the calls: 0.504 (0.390 to 0.618) and 0.508 (0.457
  to 0.561).
- Added to a model that knows the circumstances, calls change the score on all
  complete outings by +0.000 (-0.005 to +0.005).

**The penalty.** Short outings chose 0.03, the edge of the grid. A wider grid
chooses 0.1 and the published labels then give 0.545 instead of 0.587. Across
eleven penalties the held-out score runs from 0.494 to 0.622. The development
half gave 0.548 for calls and 0.407 for background, below chance, which is how
noisy a test of this size is. Centring uses each observer's own outings and no
labels, so nothing leaks through it.

## 5. Does averaging hide it?

| Labels corrected | Short | All complete |
|---|---:|---:|
| Trained on windows, average per outing | 0.501 (0.389 to 0.618) | 0.567 (0.515 to 0.617) |
| Trained on windows, highest window | 0.442 (0.332 to 0.551) | 0.566 (0.516 to 0.614) |
| Ready-made alarm score, average, all observers | 0.497 (0.418 to 0.577) | 0.502 (0.466 to 0.539) |
| Ready-made alarm score, highest window | 0.506 (0.426 to 0.586) | 0.508 (0.470 to 0.546) |

Averaging hides nothing here: the highest window does no better. The first two
rows use the same split as the 0.555 above and share its luck.

The alarm score is the more useful test. It was trained on hand-labelled
mobbing and scolding, tells them from other calls in unseen recordings with an
AUC of 0.915, and never saw a checklist. Crows on raptor outings did not sound
more alarmed, on 388 observers.

## 6. What could it have found?

Real mobbing and scolding windows were swapped into raptor outings and ordinary
calls from the same library into all others. Raptor labels were dealt again
inside each observer, 100 rounds a row. "Found" means the interval leaves out
chance.

| Raptor outings touched | Share of their calls | Short: score, found | All: score, found |
|---|---|---:|---:|
| None | | 0.50, 2% | 0.50, 1% |
| All | a quarter | 0.75, 99% | 0.78, 100% |
| Half | all | 0.66, 81% | 0.69, 100% |
| Half | half | 0.62, 55% | 0.66, 100% |
| A quarter | all | 0.55, 10% | 0.58, 87% |
| A quarter | half | 0.54, 9% | 0.56, 63% |
| A tenth | all | 0.52, 5% | 0.52, 9% |

The README's figures (0.66 and 0.577, four times in five) are right. Its
reading needed the other half: how many raptor outings must be touched. A
listed raptor is often far off or an hour away, so one in ten is believable.
One thing narrows it. Planting on a tenth of raptor outings moves the
ready-made alarm score to 0.54, just outside its real interval for the average.
So extra alarm calling on much more than a tenth of raptor outings is unlikely,
if that score works as well on whole recordings as on labelled calls.

For any other kind of change the bound is looser. Scoring every observer allows
up to 0.565, which is what alarm calls on a quarter of raptor outings give. The
table is also a little kind: the other outings got no alarm calls, though real
ones hold some.

## 7. The positive control

It reproduces (0.136, 0.065 to 0.208). It has a fault nobody noted: the 0109
head was trained on calls from 616 of these outings.

| Follows the reported count | Held out | Every observer |
|---|---:|---:|
| Calls, all outings | 0.131 (200 people) | 0.156 (382) |
| Background, all outings | 0.101 | 0.080 |
| Calls, without those 616 | 0.096 (0.017 to 0.172), 173 | 0.109 (0.055 to 0.166), 332 |
| Background, without them | 0.099 (0.023 to 0.179) | 0.088 (0.032 to 0.145) |

The planned control still passes without them, 0.110 (0.031 to 0.188). And the
README's remark stands: on new recordings background follows the count about as
well as calls do. Calls do add something beyond it, 0.069 (0.013 to 0.124).

Why background follows the count is **not settled**:

- **Outing type and season:** no. With them removed it is still 0.094 (0.039 to
  0.150).
- **Place:** perhaps in part. Comparing outings at one place, on new recordings,
  calls keep 0.127 (0.048 to 0.205) and background falls to 0.066 (-0.019 to
  0.151). The two do not clearly differ.
- **Faint crows:** a hint at most. BirdNET's last layer was applied to the
  cached windows. A third of the "crow-free" ones have a crow-family score of 1
  to 5%, under the limit. Those give 0.108, and as many background windows
  drawn blindly give 0.083 (0.054 to 0.108). The cleanest windows give 0.012,
  but as many drawn blindly give 0.017, so being clean is not the reason.
- **The head:** on background its score follows its score on the same outing's
  calls (0.30). That suggests it reads something shared by the whole recording.

## Left open

- A few other numbered codes could not be named. None had a comment that
  suggests a raptor.
- The planted calls come from other recordings, and real alarm may be milder.
- The audit's jobs were started at nice 10 but ran at 6 for part of the time.
  Something on the machine reset them, probably its scheduler service. Never
  more than three workers.
