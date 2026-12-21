# 0263 · Can recording codes identify context?

**The short codes lack a key. Only one bird and verified day cover
both of the two main codes.** We cannot attribute the changes
between these files to a specific circumstance.

[Plan](PLAN.md) · [Coverage amendment](COVERAGE.md) · [Results](results.json)

For the 247 files from the larger population the date encoded in
the file agrees with the annotations for 216. It differs for 25
and six have multiple dates in the same file. Treating the supplied
date as certain would produce five bird-days with both codes. Only
one survives verification. This is also why the [switch analysis](../0262-repeatable-handoffs/README.md)
checks both dates and excludes inconsistent recordings.

As a descriptive alternative, match the nearest unique recording
days within two weeks for the same individual, group, group size
and location code. Maximize the number matched before minimizing the
time difference. The two most common complementary suffixes bf
and af gave 40 paired days across 13 birds and seven groups, an
average of 3.3 days apart. Take file means within each bird and day
and average paired differences within birds, then equally over birds.

| af minus bf | Difference | Birds with both |
|---|---:|---:|
| Calls per sequence | −0.19 | 13 |
| Fraction with at least two calls | −9.1 points | 13 |
| Mean call length | +29 ms | 13 |
| Mean interval between starts | −19 ms | 12 |
| Mean gap | −2 ms | 12 |
| Closing vs opening interval change | +14 ms | 8 |

The mean interval difference changed sign with a seven-day
matching window or when giving equal weight to the second dates.
These measurements cover different subsets of calls. A mean
width over all calls includes the last sound. Even codes with
more explicit wording usually cover very few dates. Two files
mention a predator and two mention a dove. They give only two
paired comparisons over a single date on each side.

Run `run.py` with the 0256 CSVs. Inputs remain unchanged.

**What changed.** Use recording codes to check sampling and date
quality. Leave them out of the set of verified behavioral labels.
