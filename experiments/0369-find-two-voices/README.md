# 0369 · Finding two voices in continuous sound

**23 of 94 flagged intervals had the right times and both names.**
That is 24.5% precision and 4.1% recall in development. The detector
often chose **larger groups** in which both guessed birds were present.

[Plan](PLAN.md) · [Development scores](results.json) ·
[Error audit](nearby.json) · [Given the times](../0362-mixture-listener/README.md)

## Development

There are 562 observer-marked groups of exactly two clearly named
birds lasting 160 ms to two seconds across these 23.25 hours.
A nomination must begin within 150 ms of such a group and cover at
least half the union of the two intervals. Match once in descending
score order by time overlap. Check both names after matching.
For the shortlist keep four guesses per hour within each colony,
rounding up once. Both recorded and unchecked time count.

| Mixed listener | A | B | Total |
|---|---:|---:|---:|
| Two-name targets | 398 | 164 | 562 |
| Proposed | 1,952 | 839 | 2,791 |
| Time matched | 234 | 113 | 347 |
| Both names right | 76 | 77 | 153 |
| Shortlisted | 47 | 47 | 94 |
| Shortlist time matches | 14 | 17 | 31 |
| Shortlist both names | 9 | 14 | 23 |
| Of these, documented mates | 1 | 0 | 1 |

Among all guesses 19 of 130 two-name mate events were recovered.
Only one survived the shortlist. For the 383 labels with a 50 ms
clearance on either side, the system recovered both names on 100.
With the exact times and number supplied, 0362 got 165.

| Method | Both names, all guesses | Average precision | Both names, 94 shortlisted |
|---|---:|---:|---:|
| Mixed training and score | 153 | .064 | 23 |
| Mixed voices, ranked on detection alone | 153 | .028 | 22 |
| Single-call training and score | 115 | .036 | 18 |
| Single-call guesses, mixed ranking | 115 | .046 | 20 |

Average precision divides the sum of precisions through each exact
hit by **all** target events, including those never detected.
Resampling dates 20,000 times within colony with selections fixed
gives 17.1–33.8% precision and 2.3–7.2% recall for the first
shortlist. Twelve of 18 dates had a hit. Development falls short of
both targets. The separate evaluation follows below.

## What were the other 71?

At eight correct times, the model got just one name. For the other
63, the priority rule from [0356](../0356-continuous-rooks/README.md)
assigned 17 to overlaps with named calls, two to song, 36 to group
marks and eight to unchecked material.

As a **follow-up after seeing the error counts**, ask if the
guessed names occur anywhere in marks covering at least half
the shorter of the marked and proposed intervals. Use strict
[0360](../0360-overlapping-birds/README.md) name parsing for
groups of any size. Among the 36 group errors, 28 included both
guessed names in one group (27 larger groups and one two-name
group). Randomly reassigning the predicted pairs among these 36
within file would support 15.5 on average, including six guesses
alone in their file.

Across all 94, both names appear together in 24 two-name marks and
29 larger groups. Another eight have support spread across several
marks. This gives **61 of 94 with both birds listed nearby** against
an expectation of 27.9 after within-file reassignment. An entire
group can be longer than the excerpt. A listed bird might be silent
during the portion the detector chose. This permissive count does
not change the 23 original hits.

## How it works

Train a temporal classifier on the continuous spectra from 0356.
It distinguishes single calls, two-name groups, other groups,
unknown individuals, song and background and predicts edges of
two-name groups. Mask unchecked time in training. Share the detector
between colonies. Average the four held-date models when applying
to additional recordings. Short peaks under .43, spans outside
120–2,000 ms and regions below .25 are excluded. The settings
are in [pair_detector.py](pair_detector.py).

Run the frozen 0362 voice models on the resulting spans, with the
same test date left out in both steps. The main score multiplies
the peak smoothed detection score by the two largest voice
probabilities. No partner list or expected pairing enters it.
A model can learn the observer's ability to separate birds and
recognize a group as easily as it can learn the acoustic event.

## Additional recordings

On [17.22 hours from the other ten dates](additional.json), 72
of 95 marked groups were located among 1,113 proposals. Both names
were right in 47 of those. Every matched group had at least one
correct name. With the original limit, 13 of 70 proposals had both
names right, 18.6% confirmed and 13.7% recall. Single-voice training
got 10 of 70. The primary criteria failed.

Of the 70, **32** hit intervals marked `Ignore`. The confirmed
fraction among the other 38 was 34.2%. The subset with reviewed
labels cannot settle performance on the missing time. The
[neighbouring marks check](nearby_additional.json) supported both
names for 28 of 70 in the broader sense, including 10 larger groups.
See [0358](../0358-unheard-dates/README.md) for coverage.

## Reproduce

Requires the continuous spectra of 0356 or 0358 and models of 0362.
For additional recordings, complete 0358 first. Add `--additional`
to each of the four programs after the original runs.

```sh
p=crowgpt/.venv/bin/python
d=experiments/0369-find-two-voices
"$p" -m pytest -q "$d"
"$p" "$d/pair_detector.py"
"$p" "$d/pair_names.py"
"$p" "$d/run.py"
"$p" "$d/nearby_names.py"
```

**What changed.** Measure detection and identities separately.
Some useful guesses point to two participants in a larger chorus.
They must remain errors for the exact two-name task.
