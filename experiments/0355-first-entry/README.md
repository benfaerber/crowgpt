# 0355 · Is the mate the first bird to join in?

**Suggestive, still unresolved.** For calls by partnered birds with a
change of caller within two seconds, a mate followed 28.8% of quick
changes and 16.9% of slower changes after both birds had been quiet.
The estimated gap was 11.9 percentage points. The 95% date resampling
interval spans **−3.6 to +33.1**. This fails the [plan](PLAN.md).

[Results](results.json) · [Who comes next?](../0351-who-comes-next/README.md) · [Activity check](../0352-what-the-opener-carries/README.md)

## Conditioning on an observed change

Use immediately consecutive named non-song calls of different birds.
Require the opener to start at least five seconds into a recording and
clear of previous annotations. Neither bird can have had a named sound,
including song, end in the five seconds before the opener. The next
caller starts at 0–500 ms after its end for a quick switch or over
500 ms through 2 s for a slow switch. A chorus, repeat, unknown or
intervening label breaks the sequence.

| Colony | Quick, all eligible | Slow, all eligible | Quick, matched | Slow, matched | Mean gap |
|---|---:|---:|---:|---:|---:|
| A | 64/195 | 18/114 | 48/138 | 13/87 | +11.5 points |
| B | 7/28 | 0/12 | 2/10 | 0/7 | +13.9 points |

Counts give mates over all switches. Matched means the same focal bird
on a date with both speeds. Average within each speed, then equally
over matched dates for each bird, then equally over focal birds. This
gives 46 bird-days for 12 birds in A and only five for two birds of
one pair in B. The mean need not equal the contrast of the raw fractions.

Permuting the partner graph within sex and colony while retaining the
two triads, re-evaluating which birds had mates, gave p = .047
(19,999 permutations, A .055, B .281). The null mean was +3.0 points.
Uncertainty across dates and social groups matters even with a small
graph p value. Resampling whole social units gave −5.8 to +26.3 points.
For B, a unit resample either returns the same pair or has no data.
That interval is uninformative.

## Other restrictions

| Subset | Focal birds | Quick | Slow | Difference in points | 95% date interval |
|---|---:|---:|---:|---:|---:|
| All eligible switches, no prior quiet required | 16 | 34.3% | 26.6% | +7.6 | +1.4 to +12.9 |
| At least one participant recently active | 16 | 37.2% | 29.4% | +7.8 | −0.9 to +14.7 |
| **Both quiet 5 s** | **14** | **28.8%** | **16.9%** | **+11.9** | **−3.6 to +33.1** |
| Both quiet 10 s | 14 | 32.8% | 15.4% | +17.4 | +6.1 to +40.8 |
| No sound annotated for 5 s | 12 | 37.3% | 12.9% | +24.4 | +8.9 to +40.4 |
| Neighbours only, A | 12 | 41.0% | 29.1% | +12.0 | −3.0 to +41.0 |
| No explicit joint activity on either call | 12 | 26.0% | 22.6% | +3.4 | −17.8 to +27.4 |
| Gap of at least 100 ms | 14 | 26.7% | 18.3% | +8.4 | −9.3 to +32.3 |
| Match on second bird | 14 | 37.6% | 12.2% | +25.4 | +4.1 to +33.5 |

The apparently large difference after total quiet comes from 17/42
versus 6/39 entries, only 81 events. There are multiple overlapping
subsets. The 10 s check uses the time since the start of the file as
an upper bound on known quiet. The joint activity note filter follows
0341. Matching by file instead of day gave +12.8 points with a file
resampling interval of −1.8 to +33.6. Each resampling uses 10,000
draws separately within colonies, averaging over the represented
birds. The data are retrospective, and this subset of switches
cannot identify a cause, a listener or the probability of a reply.

## Reproduce

After [0353](../0353-perch-neighbors/README.md), run

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0355-first-entry
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
```

**What changed.** Keep the duration of the preceding quiet period and
the identities of both participants in a replication. Don't label an
opening as seeking its mate based on the lag.
