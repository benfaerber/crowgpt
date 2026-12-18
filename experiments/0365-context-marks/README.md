# 0365 · Can we interpret the context codes?

**The acoustic check is inconclusive.** On matched calls in A, a
second caller had a similar microphone delay 56% of the time under one
code and 35% under the other. Twelve birds were eligible. Seven showed
the predicted direction. No bird from B had enough matched estimates.

[Plan](PLAN.md) · [Results](results.json) ·
[Delay check](../0364-across-the-array/README.md)

The event shorthand used in the study lacks a verified key. Following
0328, we tested whether the prefixes `a` and `c` followed by capitals
might describe a bird on its own or with a neighbour. In what follows
A and C refer to those literal prefixes. We ignore the identities
suggested by the capitals. Match the remaining suffix, the bird and
the file. In 0343's isolated clips we found 58 such strata with
1,796 calls on 10 dates. Example comparisons include `apb` versus
`cGpb`. Missing notes never stand for being alone.

For each focal find the nearest different named bird's call in the
same recording within five seconds, on either side, with a stable
delay estimate on a common stereo pair. Compare the probability of a
small difference in delay. No such bird counts as missing except
for the first row.

| Quantity | Birds | A mark | C mark | One-sided p |
|---|---:|---:|---:|---:|
| Found an eligible other bird | 17 | 44.2% | 44.6% | .465 |
| Delay change under 0.5 ms | 12 | 15.0% | 18.1% | .440 |
| **Under 1.5 ms** | 12 | 35.4% | 56.2% | .089 |
| Under 3 ms | 12 | 61.5% | 71.4% | .208 |
| Other bird was a recorded mate | 11 | 23.3% | 20.4% | .628 |
| Under 1.5 ms for self-repeats instead | 11 | 97.0% | 98.4% | .281 |
| Under 1.5 ms for another caller 10–60 s away | 16 | 39.9% | 46.8% | .264 |

The main test used 223 A and 213 C calls in 31 strata over five
dates. Its C minus A difference was +20.9 points, with a 95% bird
bootstrap interval of −2.4 to +47.4. Weight each stratum within bird
by the product of its two class counts divided by their sum. Then
give each bird equal weight. Swap A and C consistently per focal for
all sign assignments. Birds can share a neighbour and recording.
The marks could describe posture, location or another activity. A
small delay does not guarantee physical proximity.

## Additional recordings

The [follow-up in 0366](../0366-sound-in-company/additional.json)
has 21 A-marked and 26 C-marked calls for this test, five birds on
three dates in the larger colony. At 1.5 ms the rates were 45.1%
and 45.9% (difference +0.8 points, bird interval −3.2 to +5.6,
one-sided p = .50). Three birds tied. There was again no matched
estimate in the smaller colony. This does not validate the codes.

After 0364 run the following from the repository root.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0365-context-marks
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** Treat these as two unresolved observer codes when
testing the sounds in 0366. A larger difference at one threshold
does not supply the missing codebook.
