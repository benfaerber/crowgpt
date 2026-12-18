# 0360 · There are names in the overlap notes

**Using just the short two-bird overlaps, a mate was the strongest
match for 12 of the 16 partnered birds.** Individually timed calls
gave 13. Combining the two gave 14, including both members of the
same-sex pair. This supports a relationship signal in two different
parts of the same records. It does not establish that mates prefer
taking turns.

[Plan](PLAN.md) · [Results](results.json) · [Extra date and permutation checks](triangulate.json)

## An overlooked field

[0328](../0328-outside-evidence/README.md) treated group marks as having
unknown callers. [0340](../0340-social-timing/README.md) left them out.
The source field for an inseparable overlap really is just a group code.
The **comment** often lists the participants. An earlier description of
the data documents this convention. No order or individual times within
a group are available.

We require every comma-delimited entry to start with a different exact
roster name, optionally followed by an underscore and notes. Exclude
unseen, uncertain or unknown identities and song. Never infer participants
from initials, social context or expected partnerships.

| Group labels | A | B |
|---|---:|---:|
| Total | 901 | 480 |
| Incomplete, uncertain or rejected | 205 | 100 |
| Three or more named birds | 225 | 173 |
| Two names | 471 | 207 |
| Of those, no longer than one second | 437 | 150 |

## Do mates take turns more often than they overlap?

Count a quick change when two consecutive named non-song callers are
different, neither label overlaps anything else and the second starts
0–500 ms after the first ends. Compare with all accepted two-bird group
marks. Ignore order in both. There were 295 mate pairs among 886 quick
changes and 162 among 678 group events.

Those raw fractions include singles and reflect differences in how much
each bird called. The planned comparison keeps **the same paired bird
on the same day** in both categories. Give both participants credit,
average the two shares separately over eligible dates within each bird,
then average birds. This gave 157 bird-days, 1,403 quick and 990 group
participations, with reuse of events.

| Fraction involving a mate | Quick | Overlapping | Difference in points | 95% date interval |
|---|---:|---:|---:|---:|
| A | 38.1% | 35.4% | +2.7 | −6.0 to +11.3 |
| B | 44.0% | 42.0% | +1.9 | −12.6 to +15.3 |
| Combined | 39.6% | 37.1% | +2.5 | −4.9 to +9.7 |

The primary difference failed the plan (two-sided p = .431 on 99,999
sex-preserving partner permutations). Resampling entire social units
gave −1.3 to +7.7 points. We used 10,000 draws for each interval,
stratified by colony. Counting at most one event per dyad per five
seconds gave +0.4 points. Adding 172 separable overlaps to the overlap
category gave +3.1. Restricting overlaps to one second gave +0.8.
Requiring only bare names gave +11.4 but a date interval of −3.8 to
+22.2. These checks cannot exclude annotation and visibility effects.

## Can we still recover relationships?

For a two-bird overlap lasting at most a second, both starts must be
within a second if the annotation encloses them. Give each bird one
participation and their link one count. Never assign either an exact
time or an additional link to an outside call. For the combined test,
add these counts to the 0340 counts before normalizing. A partner
wins a comparison against an alternative of that partner's sex when
their normalized count is higher. Ties get half. First choice compares
with all other birds, without sex, and requires a unique winner.

| Source of links | A rank | B rank | Pooled rank | First choice | 95% date range, first choices |
|---|---:|---:|---:|---:|---:|
| Individually timed | 96.5% | 100% | 97.4% | 13/16 | 8–14 |
| Short two-bird overlaps alone | 93.4% | 100% | 95.1% | 12/16 | 5–14 |
| Combined | 96.5% | 100% | 97.4% | 14/16 | 8–15 |

Eleven birds were right in both separate tests. For the combined graph,
deleting a day at a time left 9–10 of 12 right in A and 2–4 of 4 in B.
The pooled rank interval from redrawing dates was 80.4–98.1%. None
of 99,999 shuffled social assignments matched the pooled rank in any
of the three rows. B alone gave p = .056. These permutation and date
checks are follow-ups and share data with previous experiments.

Dropping the individually labelled calls explicitly marked as part
of a group left the original primary rank unchanged. Allowing all
two-bird durations in the combined network gave 97.2% in A and 100%
in B. Adding larger short groups with one vote split across all their
pairs gave 96.5% and 100%, giving each pair a full vote gave 94.4% and
100%. In A's later year, dropping the bird that changed partners gave
a combined 84.8% and 8/11 unique first choices correct. Many of the
same birds recur and the later year is sparse.

## Reproduce

Use the same original labels as 0340. From the project root run

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0360-overlapping-birds
"$py" -m pytest -q "$d" experiments/0355-first-entry
"$py" "$d/run.py"
"$py" "$d/triangulate.py"
```

The tests enforce strict parsing, per-group weights, no cross-links
from imputed times, and day matching. The 0355 contrast accepts two
matrices of counts regardless of the class of event they describe.

**What changed.** Keep participant sets alongside indistinguishable
overlaps. They carry a strong association signal and could serve as a
separate test for a listener that tries to hear two voices at once.
The current records give little reason to call alternating and
overlapping events two different kinds of social relationship.
