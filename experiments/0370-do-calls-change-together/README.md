# 0370 · Do two birds change their calls together?

**Neither planned test passed.** Nearby calls from different rooks
had a weak tendency to change in the same spectral direction. The
recording itself can produce this pattern. The tendency to make
longer or shorter calls together was close to chance.

[Plan](PLAN.md) · [Development results](results.json) ·
[Previous test of the opening call](../0352-what-the-opener-carries/README.md)

## Compare the same two voices

Take one exchange between A and B and another at least five seconds
later from the same ordered birds in the same file. An exchange here
means two consecutive individually marked non-song calls separated
by 50–500 ms. Require a clear 50 ms margin around each. Of 6,816
individually usable calls in 0356's recordings, 551 contribute to 303
exchanges giving 458 comparisons in 88 ordered pair and file groups,
57 ordered pairs and 13 dates. Calls are reused.

If A's call grew longer, did B's? For spectral shape, did the changes
in A and B have a positive dot product? This gives the same decision
as choosing the assignment with smaller total squared spectral
distance. Weight comparisons by 1/(n−1), with n the number of
exchanges before the five-second exclusion, and award ties half a
point. Fifty percent would mean neither direction dominates.

| Measurement | A | B | Pooled | 95% date interval | Adjusted p |
|---|---:|---:|---:|---:|---:|
| Duration | 48.7% | 49.1% | 48.7% | 39.9–57.2% | .645 |
| Spectral detail | 56.3% | 61.4% | 56.9% | 50.8–65.4% | .088 |
| Smooth spectral envelope | 59.8% | 63.4% | 60.2% | 57.6–66.4% | |
| Received level | 58.4% | 43.8% | 56.5% | 49.2–61.8% | |
| Nearby quiet intervals | 91.6% | 100% | 92.7% | 89.2–97.2% | |

For detail remove the smooth envelope from a relative power spectrum
on the loudest channel, ignoring the first and last 20 ms. Compare
unit vectors of these residuals. This measures spectral similarity
without requiring a single dominant pitch. Circularly shifting B's
calls within ordered pair and recording 19,999 times gave unadjusted
p = .044 for detail, .088 after Holm correction for two tests.
Intervals resample whole dates 20,000 times within colony. The shifts
assume a stable relationship within the recording. The intervals
refer to the same individuals and observer.

## The quiet control reveals a problem

The 160 ms unmarked clip closest to A is often **the same clip**
as the one closest to B. This creates an extreme score even without
a marked call. Requiring four distinct background starts left 85
comparisons in 78 exchanges. In these, quiet detail gave 57.6%
(51.3–70.9%), call detail 48.9% and call envelope 51.1%.
Distinct starts can still be close together. Nearby noise, reverberation,
common calling conditions and observer selection can mimic similarity.

| Restriction | Exchanges | Duration | Detail | Envelope |
|---|---:|---:|---:|---:|
| Same strongest microphone per bird | 257 | 44.5% | 58.8% | 64.0% |
| Matched arrival delays per bird | 96 | 36.2% | 57.3% | 53.2% |
| 5 to 60 seconds apart | 71 | 39.1% | 44.3% | 61.1% |
| At least 60 seconds apart | 275 | 50.1% | 58.8% | 60.1% |
| Gap at least 150 ms | 180 | 44.7% | 55.6% | 58.1% |
| Mates only | 118 | 39.6% | 63.1% | 60.3% |
| Others | 185 | 54.4% | 53.1% | 60.2% |
| Gap over 0.5 through 2 s | 179 | 53.1% | 53.9% | 56.6% |
| Same bird twice | 1,443 | 62.2% | 88.0% | 79.8% |

The higher detail score among mates is a secondary observation.
In B the estimate for other birds is higher. The large same-bird
result is a useful check that consecutive repetitions preserve
sound. It does not establish copying between individuals.

## Additional recordings

Only [19 comparisons on four new dates](additional.json) were
possible. All were in colony A, spanning 24 exchanges and nine
ordered pairs. Duration scored 45.2%, spectral detail 29.0% and
the envelope 48.4%. The quiet-interval control still scored 80.6%.
The spectral tendency in development did not repeat here.

## Reproduce

Use 0343 and the 0364 arrival-delay cache. For new recordings run
0364's additional extraction first and add `--additional` to both
programs. The tests include forced parallel and opposite changes
and a direct comparison to crossed acoustic distances.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0370-do-calls-change-together
"$p" -m pytest -q "$d"
"$p" "$d/colour.py"
"$p" "$d/run.py"
```

**What changed.** Do not call this an imitation signal. In acoustic
comparisons require independent background samples even for birds
calling within half a second.
