# 0396 · A recording can share a bird's rhythm

**All 40 live zebra finch sessions and all 15 natural-sequence
playbacks showed better pace matching than their rotation means.**
A bird can answer a recording. A recording cannot change its
behavior to answer that bird. This is a strong transfer of the
rhythm measure and a failed test of its specificity to two-way
interaction.

[Plan](PLAN.md) · [Full results](results.json) ·
[Direction test](../0397-which-side-listens/README.md)
· [First flock](../0394-two-bird-clocks/README.md)

## What changes together?

Take one start from each side no more than half a second apart.
Measure each side's own preceding and following intervals between
calls, requiring all four to be 0.2–4 s. Compare the average absolute
mismatch of the real before and after intervals with the mismatch
after exchanging before and after on one side. The gain is the
crossed mismatch minus the actual one. A positive score means the
pace changes line up. We kept all eligible comparisons, including
ones sharing a call.

Circularly shift the intervals of every qualifying run, independently
on each side. This keeps the start, end and the exact list of periods
and largely preserves their order. Recompute all anchors after each
shift. A change of pace can arise from one animal, a shared event or
two animals adjusting to one another. The shift test can detect all
three. It also preserves some structure, so compare the gains to
their actual shift means.

## Session-balanced estimates

Give each comparison equal weight within session and each session
with at least 25 comparisons equal weight. These are differences
in mismatch in milliseconds. The last column counts sessions above
their shift mean.

| Recorded participants | Sessions | Comparisons | Gain | Rotated | Excess | Above |
|---|---:|---:|---:|---:|---:|---:|
| Two live birds | 40/40 | 149,386 | 167 | 25 | 142 | 40 |
| Later live sessions only | 14/14 | 25,690 | 209 | 32 | 177 | 14 |
| Live bird and recorded sequence | 15/15 | 12,450 | 142 | 18 | 124 | 15 |
| Live bird and random intervals | 12/16 | 2,630 | 224 | 68 | 156 | 12 |
| Live bird and fixed intervals | 0/14 | — | — | — | — | — |
| Live bird and responsive model | 7/8 | 4,632 | 191 | 38 | 154 | 7 |
| Live bird and responsive timing, random calls | 11/11 | 6,834 | 118 | 14 | 104 | 11 |

Fixed intervals exceeded the 4 s limit by design. Only 29 comparisons
across 14 sessions met the criteria, possibly from detector errors.
Including zeros the excess was 2 ms (p = .484). For each other
condition shown, no one of 1,999 rotations reached the actual
equal-session mean (upper tail .0005 with the observation included).
That is a conditional test of interval order within these recordings.
Reusing calls and subjects limits population inference.

For live sessions the middle 95% of rotation means was 17–33 ms.
One set of ten bird-disjoint pairs, chosen by session number,
gave 130 ms of excess. Removing all sessions of each bird in turn
gave 129–155 ms. Excluding starts less than 100 ms apart retained
140 ms. When all comparisons are pooled the uncorrected live gain
was only 91 ms. The busiest sessions get much more weight that way.

## Same bird, different partner

The 11 living birds paired with a recording also appeared in live
pairs. For each, average the excess score over that bird's live
sessions and subtract its mean with a recording. The result was
**−5 ms**, with just 5 of 11 positive (one-sided paired sign-flip
p = .575). Without the rotation correction it was −6 ms. A
maximum set without reused live partners gave −14 ms across nine
comparisons. Restricting to the later 14 live sessions gave +41 ms
for ten birds (six positive, p = .113), but −19 ms for six
disjoint comparisons. These data do not establish equivalence or a
reliable live advantage. [0397](../0397-which-side-listens/)
tests direction instead.

This is a useful warning for the [sperm whale analysis](../0390-phase-errors/).
A shared pace change can be a real timing pattern without indicating
reciprocal adjustments. No species transfer of a causal mechanism
follows from the same formula working in two species.

## Data audit

We read all 104 design sessions. Of 2,193,029 detections, 469
repeated the same start, day and side. We kept one per such group,
leaving 2,192,560 onsets, including 1,242,394 live and 262,194
yoked. There are 21 distinct bird IDs in the design. These are
automated detections in existing recordings with a side assignment.
Neither caller names nor call types enter the timing comparison.
We used all available session times. The original study's narrower
time window is a separate check in 0400.

The first 26 live sessions include missing segments. We split on
either adjacent gap flag, day changes and all periods outside the
allowed range. The 260 adjacent discrepancies from supplied latency
columns occur only in sessions 1–26. We recompute all intervals from
onsets. The later 14 sessions still have four flagged boundaries,
which we also respect. Under 0.05% of live onsets have an opposite
one within 50 ms. Such a small number may reflect overlap handling
by the detector. The session files include the per-day coverage
through the span between each segment's first and last start. This
span excludes unobserved tails and differs from recorded hours.

We matched design IDs before scoring. Playback IDs differed in case
in session 1015 and lacked the numeric suffix in 2001 and 2002. The
living ID matched each time. Two random-choice session numbers
(5029 and 5030) were transposed in the metadata. Matching both IDs
reciprocally resolved the swap without using sound or timings.
Session 7 has a left/right disagreement between two keys. Both
agree on the live pair. The sorted indices in our tables are
independent of physical channel.

## Reproduce

Use the checked local event archive and design sheet. The original
researchers tested response timing, rates and acoustic flexibility.
This is a secondary analysis. The origin note in the local cache
identifies the data, methods, version and study. The parser reads
each table, checks coverage and builds compressed arrays. The
rotation code is tested against 0390 for individual random series.

```sh
p=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0396-live-and-replayed
"$p" -m pytest -q "$d"
"$p" "$d/call_tables.py"
"$p" "$d/run.py"
```

**What changed.** A close match in changes of pace is a candidate
for a timing study. It cannot by itself demonstrate that two
participants listened to each other.
