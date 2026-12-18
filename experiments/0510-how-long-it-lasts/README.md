# 0510 · Does movement follow the end of a call?

**No evidence here.** In 246 overlapping comparisons in
seven bouts, sound followed the longer member of a pair.
Movement, on average, went in the opposite direction.

[Plan](PLAN.md) · [Contrasts and nulls](results.json)
· [Onset result](../0509-a-motion-at-each-call/README.md)

### Same latency, different state of the call

Keep the same hour. To avoid running into a subsequent
mark even under reassignment, require space for the
longest call in the bout at every onset. That leaves
94 of 100 calls across ten bouts. Seven had an eligible
difference of at least 80 ms, with 113, 6, 91, 28, 2, 4
and 2 comparisons.

Take two windows at identical delays after each onset,
first when both are still sounding, then after the short
call has ended but the long one continues. Trim 20 ms
from each end of both intervals. Compare log magnitude
(long minus short) in the second window less the first.
This subtracts a constant level difference between the
calls. Weight pairs equally in a bout, then weight bouts
equally. Exponentiate, so 1 indicates no change.

Reassign the entire traces across duration slots within
each bout 99,999 times, keeping common timing intact.
Rotations preserve much of the local ordering. Counts
are the number of scores at least as large as the real
score, including the observed one. They depend on
exchangeability within bouts. Pairs reuse calls.

| Channel | Ratio | Positive bouts | Shuffles / 100,000 | Rotations / 100,000 |
|---|---:|---:|---:|---:|
| Dynamic movement | .850 | 1/7 | 88,851 | 91,832 |
| Sound 700–3,200 Hz | 2.397 | 5/7 | 55 | 235 |
| Sound 20–200 Hz | 1.686 | 6/7 | 16 | 62 |
| Movement 1–4 Hz | .865 | 3/7 | 77,820 | 75,400 |
| Movement 4–12 Hz | .971 | 3/7 | 59,549 | 62,231 |
| Movement 12–23 Hz | .857 | 2/7 | 86,078 | 86,278 |

Movement was already weaker for longer calls during the
first interval (.75) and remained weaker in the second
(.64). The second interval alone gave 2.09 for higher
frequency sound, 1.15 for lower. The lower sound band
has finite rejection above 200 Hz. It may include vocal
energy, wind or recording artifacts. Sound also supplied
the original labels. It's a check of the comparison.

* Weighting all pairs alike gave .789 on movement and
  3.81 on the higher sound band. Shifting the movement
  clock by ±20 or 40 ms gave .881 to .964. Requiring
  60, 100 or 120 ms separation gave .964, .799 and .776.
* In a secondary look at **starts** with the 0509
  method, movement filtered into 1–4, 4–12 and 12–23 Hz
  gave mean ranks of 78%, 66% and **88%** against nearby
  timing alternatives. The last had a group similarity
  beaten by none of 99,999 draws. These are correlated
  exploratory tests on the same single tag. Filtering,
  frequency folding during downsampling, and mechanical
  vibration can all complicate interpretation at 50 Hz.

Run `python run.py` after 0508 and 0509, same environment.
The saved matrices of summary statistics include all bands,
differences and weights.

**What changed.** Use movement only as evidence for a
short event near onset. Check for recording and vibration
effects before describing a body movement. Do not infer
flight, a visible gesture, caller identity or a response.
