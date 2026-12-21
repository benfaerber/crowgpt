# 0211 · Does a new sound predict that the original one stops?

**The natural archive gives no stable evidence of stopping or delay.**
In the reserved group, the original sound continued in 58.3% of
matched early entries versus 53.7% where the other sound had yet to
enter. The difference was +4.6 percentage points, with a 95%
contributor-weighted interval from −5.7 to +14.9 points. Either
direction remains plausible.

Of 17,817 locally indexed files, 49 were excluded for the visual
controls and examples, 4,870 were mono and 11,676 lacked a usable
reference. 1,222 allowed a test in at least one direction. Learn
both stereo positions in one temporal half, leave a one-second gap,
and apply 0208 in the other. Reverse the halves where possible.
The activity model excludes the recordist whose file is being scored.
Each candidate sound must coincide with broad species detection in
the original file. Neither position guarantees a single bird.

Match the conditions of [0197](../0197-interrupted-runs/README.md) in the
same temporal half. Give every recordist equal weight. These are new
measurements on a previously explored archive.

| Sample | Matches | Contributors | Early entry | No entry yet | Difference in points |
|---|---:|---:|---:|---:|---:|
| All seven species, development | 118 | 35 | 69.5% | 63.1% | +6.4 [−5.8, +19.6] |
| All seven species, reserved | 141 | 34 | 58.3% | 53.7% | +4.6 [−5.7, +14.9] |
| American Crow, development | 36 | 13 | 79.6% | 74.0% | +5.6 [−6.5, +19.3] |
| American Crow, reserved | 22 | 12 | 55.3% | 53.2% | +2.1 [−21.0, +16.9] |

The reserved pooled contrast was −18.3 points at probability 0.25
and +8.7 points at 0.75. The weak threshold gives contradictory
results between splits. Among detected continuations, timing relative
to matched forecasts changed by −52 ms [−147, +21] in the reserved
pooled sample. The old delay did not replicate.

Among 917 intervening starts in the reserved overlap test, 474 were
within 60 ms of an opposite start. A smaller pace gap during overlap
(+26 ms advantage) can also arise from tracking a single sound twice.
Excluding test halves with more than 20% near coincidences moved the
central fraction from 29% to 57%. This exclusion itself selects
against coincidence. Shifting B inside each temporal half breaks
echo alignment as well as any real synchrony.

Run `split.py`, `run.py 0`, `run.py 1`, then `placebo.py` after 0208.
[Design](PLAN.md) · [Development](part0.json) · [Reserved](part1.json) ·
[Displaced reserved runs](shifts1.json)

**What changed.** Do not infer turn taking from this archive test.
Investigate whether the apparent concentration of simultaneous starts
is also a measurement artifact.
