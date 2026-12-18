# 0441 · One observed contrast, three incompatible explanations

The rate in [0439](../0439-raven-audience/README.md) was higher
in **eight of eight** comparisons of the same two ravens with
two different audiences. In all eight comparisons the faster
condition could have **more calls**, **exactly as many calls**,
or **fewer calls**. All three joint solutions survive even
after adding a hypothetical time grid and small integer counts.

[Plan](PLAN.md) · [Joint enumeration](results.json)

## Why the number of calls is not identified

Use A for the audience with the victim's kin and no aggressor
partner, B for the opposite audience. If the rate is count
divided by duration, then

```
count A / count B = (rate A / rate B) × (duration A / duration B)
```

With equal duration the direction of the two effects must
agree. With unconstrained duration just assign one call to each
attack. Duration is now the reciprocal rate. Giving one side
two calls and setting duration to twice the reciprocal rate on
that side leaves the reported rates unchanged. Every repeated
use of an attack in this construction uses the same counts.
These are mathematical examples. We have no evidence the actual
encounters lasted those lengths.

## Even if times are discrete

For each candidate count, divide by rate, find the nearest
positive grid point and recompute the rate. Require agreement
within half the last displayed decimal place for eight- or
nine-place values, and half a unit in the ninth place for
three short terminating decimals. Enumerate all joint solutions
for the eligible pairs, keeping each encounter consistent.
The grids are in subdivisions of one duration unit. The table
does not document an acquisition grid.

| Ticks per unit | Largest count allowed | Rates explained / 103 | Multiple counts fit | Opponent pairs possible / 6 | All more / same / less* |
|---:|---:|---:|---:|---:|---:|
| 100 | 20 | 93 | 79 | 5 | 5 / 4 / 4 |
| 1,000 | 1 | 75 | 0 | 3 | 0 / 3 / 0 |
| 1,000 | 2 | 87 | 75 | 4 | 4 / 4 / 3 |
| 1,000 | 5 | 101 | 87 | 6 | 6 / 6 / 6 |
| 1,000 | 20 | 103 | 102 | 6 | 6 / 6 / 6 |
| 10,000 | 5 | 101 | 94 | 6 | 6 / 6 / 6 |

\* Number of pairs admitting the stated direction on **every**
comparison in that pair. With a cap of five and 1,000 ticks
the two unrepresented records are outside the 14 matched
events. With a cap of 20, all 103 fit.

## How similar would the durations have to be?

Let the longer encounter last at most a factor F times the
shorter. A rate ratio strictly above F then implies more calls,
regardless of the grid. These are **assumptions**, not recording
metadata. Counting comparisons with a guaranteed increase gives
the following bounds.

| F | Same opponents / 8 | Same caller / 98 | Same caller and within two bystanders / 18 |
|---:|---:|---:|---:|
| 1 | 8 | 94 | 17 |
| 1.1 | 7 | 92 | 16 |
| 1.25 | 7 | 90 | 16 |
| 1.5 | 6 | 82 | 13 |
| 2 | 5 | 69 | 10 |
| 3 | 4 | 42 | 7 |
| 5 | 2 | 20 | 4 |

The weakest same-opponent rate ratio was only 1.025. A duration
difference of that factor could account for that observation.
Even the stronger comparisons have no documented duration bound.
The comparisons reuse events. None count as additional replicates.

Run `python run.py` with NumPy and the 0439 source workbook.

## What changed

Retain the rate as a clue about the audience under these
conditions. Avoid attributing that clue to extra calls or a
faster sequence within the attack. For that distinction we
need attack boundaries and every call onset, including attacks
in which the bird stayed silent.
