# 0268 · Matching call times to archived audio

**Later acoustic boundaries lined up after fitting only the first
sound.** This makes the table useful for studying actual audio.
For a current count and file index, use the stricter
[0270 audit](../0270-check-clock-alternatives/README.md).

[Design](PLAN.md) · [Frozen method](LOCK.md) · [Results](results.json)

## Clock inference

The 0260 table contains 2,269 Xeno-canto calls in 796 excerpts.
The companion list gives 354 archive IDs without a row mapping.
The recording database marked 192 as downloaded. A second local
species folder held 353. Of those, 343 have parseable clocks.
The other collection had no exact local match. The table contains
four more wild calls overall than the count reported with the
study. We use the supplied rows throughout.

The proposed mapping treats the catalog timestamp as the end of
the original recording, interprets it on a Central European clock,
converts to UTC and subtracts header duration. This is an empirical
rule for these export times. It makes no claim about actual time
zones in the field. Allow one second either way. There was one
candidate among listed IDs for 577 excerpts with 1,642 calls
and none for the other 219. Different excerpts of the same
recording can have different rounding errors.

## Independent acoustic check

Choose settings on 135 excerpts from 22 recordists. Locate the
first call by its two edges within ±1 s. Score later events using
the same shift without fitting those later times. Use the mean
level 15–95 ms inside each boundary minus the outside level.
The held-out test has 442 excerpts, of which 362 have at least
two calls, with 1,584 later boundaries and no missing contrasts.
Average within excerpt, then within recordist. Resample
recordists for the 95% intervals.

| Held-out contrast | dB | Recordists favoring the alignment |
|---|---:|---:|
| Estimated later boundaries | +18.22 | |
| Clock alone | +.23 | |
| Displaced ±300 ms | −4.31 | |
| Other recordists' recordings | +.28 | |
| Advantage over displacement | +22.53 (20.62 to 24.55) | 66/66 |
| Advantage over wrong recordings | +17.93 (16.29 to 19.64) | 65/66 |

For the exploratory conservative subset require agreement between
first-only and all-call shifts within 30 ms and strong contrast
at both sets of boundaries. This retained 321 of 362 multi-call
test excerpts and 269 of 7,047 searches on wrong recordings.
Wrong recordings can contain similarly paced calls. This check
does not yield a posterior probability of correct identity.

Combining development and validation initially retained 1,332
calls in 426 excerpts from 238 originals. The later catalog search
found competing candidates for some of these. Two originals had
more than half a second of header-versus-decode disagreement.
See 0270 for exclusions.

Run `link.py` after the 0260 import and then `run.py`.
The ignored outputs include candidate and alignment tables, both
shifts and the corresponding call times. A first-only search can
itself read past a future boundary. The conditional forecast in
[0269](../0269-listen-to-the-third/README.md) uses a separate,
censored search.

**What changed.** The recorded sound can be paired with the
annotations with evidence from independently located boundaries.
Use these alignments for retrospective tests and keep alternative
sources and timing errors visible.
