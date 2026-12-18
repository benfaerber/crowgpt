# 0364 · Where were the callers?

**Accounting for microphone delays weakens the timing
result.** In A, mates started within one second 112 times in the usable
five-second blocks. Matching on recording alone gives about 89 expected.
Matching on recording **and** the change in microphone delays gives 100.
Among calls with large changes, just 3 of 11 opportunities were close
in time. There is little evidence here for distant coordination.

[Plan](PLAN.md) · [Scores](results.json) ·
[Original timing test](../0341-within-five-seconds/README.md) ·
[Perch observations](../0353-perch-neighbors/README.md)

## The same voice as a check

Sound takes time to travel. For each call measure how much later one
microphone heard the signal than another. For two sequential calls
measure how much that delay changed. Accept an estimate only when the
first and last halves of **each** call agree with its whole within
0.5 ms and the whole-call correlation peak clears .035. In files with
several stereo pairs choose the one with the strongest weaker peak.
The known callers enter only after the delay measurements.

| Recorded starts ≤ 1 s apart | Usable / possible | Change ≥ 3 ms | Change ≥ 6.67 ms |
|---|---:|---:|---:|
| A, same bird | 1,181/1,628 | 4 | 2 |
| A, different birds | 434/516 | 134 | 83 |
| B, same bird | 108/336 | 1 | 1 |
| B, different birds | 27/69 | 8 | 6 |

A large shift was much rarer for a repeated bird than for a change
in caller. The plan's preliminary check passed. The microphones
were distributed around each aviary. We assume adjacent channels are
paired, look only within recordings and do not require the same
offset between devices across files.

What can this measure? If direct sound dominates, the microphones are
fixed, and relative clocks do not drift, a change of 3 ms is roughly
one metre of change in path-length **difference**. Moving the source
changes either path length by at most the distance moved. The two
emitters would therefore have to be at least roughly half a metre
apart. Echoes, movement and manual synchronization can break the
interpretation. A small change can arise even when two sources are far
apart. These are acoustic proxies, with no calibration to real positions.

## Does fast timing survive the comparison?

Use 0343's separated calls. Each pair of different birds' calls in the
same full five-second block is an opportunity. In each file and delay
bin, measure the fraction of opportunities with starts no more than
one second apart. Subtract that fraction for each opportunity, sum
by pair, normalize for individual numbers of calls, then compare mates
with other birds of the same sex as the mate. As in 0340 each partnered
bird has equal weight, including ties for absent data.

| A, change in delay | Close / opportunities for mates | Expected close | Close / opportunities for other birds |
|---|---:|---:|---:|
| Under 0.5 ms | 67/152 | 61.74 | 40/124 |
| 0.5 to <1.5 ms | 27/64 | 22.58 | 52/161 |
| 1.5 to <3 ms | 15/28 | 12.02 | 71/206 |
| 3 to <6.67 ms | 1/5 | 1.67 | 43/164 |
| ≥6.67 ms | 2/6 | 1.98 | 76/249 |

In A, large changes accounted for just **11/255** mate opportunities
compared with **413/904** for others. Even inside five seconds the two
groups had quite different acoustic surroundings. A timing comparison
without any matching would mix that difference into the result.

| Mate outranks same-sex alternative | A | B |
|---|---:|---:|
| File only, including unstable estimates | 87.7% | 62.5% |
| File only, stable estimates | 85.6% | 77.1% |
| **File and change bin, stable** | **75.6%** | **45.8%** |
| Same but require .06 peak | 67.3% | 52.1% |
| No split-half check | 74.4% | 33.3% |
| Only changes ≥3 ms | 52.7% | 52.1% |
| Only changes ≥6.67 ms | 45.4% | 52.1% |

A passed its primary comparison (p = .00716, 99,999 sex-preserving
graph shuffles). Its middle 95% over 10,000 whole-date resamples was
51.2–81.2%. Removing individual dates gave 66.1–78.9%. The stricter
peak threshold missed the bar (p = .059). In B all 30 stable mate
opportunities came from one link on one day. Both the expected and
observed numbers of close starts were 12. Rank can differ from 50%
even then because the alternatives need not all have zero residuals.

File and delay strata use the observed links, including mates. The
permutation test exchanges bird labels within sex. It cannot account
for two mates consistently choosing particular parts of the aviary
or the observer finding those birds easier to identify together.
A pair of calls can share an endpoint with other comparisons.

## Additional recordings

The [separate test on ten dates](additional.json) weakened the
case for excess mate timing after this adjustment. In A, 21 of
45 mate opportunities were close compared with 19.7 expected.
The residual rank was 49.0% (p = .543, 95% date interval
40.3–66.6%). Although all nine mate links were represented,
only 95 changes gave usable delays. B had just four such
changes and no qualifying mate opportunity in the adjusted
test. Keep the initial result specific to the development dates.

## Reproduce

From the repository root after 0343, with the original files still in
place, run the following. The extraction checks all 6,816 calls and
their original delay measurements. Use `--additional` on both scripts
to run the same tests on the complement of the original dates after
0358. Keep those estimates separate.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0364-across-the-array
"$py" -m pytest -q "$d"
"$py" "$d/arrival.py"
"$py" "$d/run.py"
```

**What changed.** There is still a within-recording association in A
after a coarse spatial adjustment. The apparent separation of the
birds explains part of it and leaves little evidence to test at large
delay differences. This cannot establish that a bird called to its mate.
