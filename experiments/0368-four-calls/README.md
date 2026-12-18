# 0368 · What does four-call alternation tell us?

**Rooks alternated in 17 of 33 clean two-bird blocks. Their own
rhythms already predict about 15.** Shuffling caller names predicts
only 10. An apparently distinctive exchange is easy to overinterpret.

[Plan](PLAN.md) · [Results](results.json) · [Listen to two examples](../0359-social-notebook/README.md)

## Count the ways two trains of calls can fit

Take two birds calling for two time units apiece, twice each, with
four units between each bird's starts. In an eight-unit block there
are exactly two ways their calls can fit without overlapping. Both
alternate. Shuffling the letters A, A, B, B would give alternation
only one time in three.

For each five-second block with exactly two named callers, each
calling at least twice, require complete non-overlapping calls and
no other marks. Preserve each bird's entire rhythm and every duration.
Slide each bird's series independently to every microsecond where
the whole series would fit. Keep placements with no overlap. Count
the fraction containing at least four consecutive alternating calls.

With x and y microseconds of slack, a pair of translations i, j
lies in a rectangle. For a given value d of j−i the order and gaps
between birds are fixed. To count placements with j−i ≤ d, reflect
i about x/2 and count points under the diagonal (x−i)+j ≤ x+d by
inclusion and exclusion. Take differences between successive
boundaries where the order or feasibility changes. The code checks
against brute force on small grids, including exact endpoint ties.

## Results

The main 33 blocks span 170 calls, 22 dyads and 16 dates. Alternation
was inevitable in four and impossible in four. The other 25 blocks
span 14 dates. Pool their probabilities and the eight fixed outcomes
using a Poisson binomial distribution. This assumes independent
placements between blocks.

| Reference | Expected blocks with ABAB or BABA | Upper tail for 17 |
|---|---:|---:|
| Shuffle names, preserving totals | 10.43 | .013 |
| Translate both series, permit overlap | 16.33 | .473 |
| **Translate and require no overlap** | **15.33** | **.273** |

The difference from the planned reference is +5.1 percentage points.
The interval from 20,000 date resamples within colony runs from
−6.4 to +15.4 points. Eight dates contribute a positive difference
and six a negative one. There is little information in B.

| Selection | Blocks | Informative | Observed | Expected with rhythms and gaps |
|---|---:|---:|---:|---:|
| A | 29 | 23 | 16 | 14.36 |
| B | 4 | 2 | 1 | 0.97 |
| Recorded mates | 11 | 9 | 6 | 4.90 |
| Others | 22 | 16 | 11 | 10.43 |
| Exclude the two example files | 32 | 24 | 16 | 14.50 |
| Shift boundaries by 2.5 s | 37 | 26 | 14 | 16.83 |
| Four seconds | 21 | 16 | 11 | 10.66 |
| Eight seconds | 51 | 42 | 18 | 15.76 |
| Require 50 ms gaps | 27 | 18 | 14 | 13.01 |
| Returning birds in 2021 | 9 | 7 | 7 | 6.23 |

These results depend on fixed clock boundaries and the observer's
ability to label birds separately. An interaction changing the
within-bird rhythm could be lost when we hold that rhythm fixed.
The result says little about the much more common case of a single
caller change, or why particular birds call in the same few seconds.

## Other checks

In [0342's individually miked zebra finches](../0342-other-flocks/README.md),
226 of 615 eligible blocks showed alternation, against 196.31 expected
from the rhythms (upper tail .002) and 215.69 from order shuffling
(.195). The direction was positive on all four days. On day one
there were 23 against 14.91 in 49 blocks. On later days there were
203 against 181.40 in 566. This test uses distinct **starts** only.
The file has placeholder durations. Four sessions of one flock and
many dependent calls limit the inference. Treat this as a lead for
comparison, with no conclusion about species differences.

For an artificial case with 84 of 174 legal placements alternating,
the reference expects 24.14 of 50. A rounded 24 gives p = .57 and
imposing all 50 gives p < 10⁻¹⁵. This tests a large imposed effect.

## Reproduce

Use the verified local labels of 0340 and times of 0342.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0368-four-calls
"$p" -m pytest -q "$d"
"$p" "$d/run.py"
```

**What changed.** Keep alternation as an illustration. Repeated
observations across dates carry much stronger evidence of a
relationship than an isolated sequence of four calls.
