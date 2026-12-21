# 0198 · A collision can hide an unchanged next call

Use 343 stereo Hooded Crow solo files, with 835 usable positions in
regular runs. Mix another bird halfway to the expected next beat, then
move that bird to 1.6 seconds after the current call. Use the same
original run both times. Three relative levels and two channel
placements give 5,010 paired trials. These repeated excerpts are
engineering controls.

| Positioning | Actual continuations | Eligible early / delayed | Eligible both | Detected continuation early / delayed in both |
|---|---:|---:|---:|---:|
| Natural channels | 1,476 | 351 / 476 | 312 | 303 / 310 |
| Artificial stereo | 1,476 | 1,013 / 1,232 | 927 | 915 / 927 |

Eligibility requires identifying the last two A calls and B's placed
onset within 100 ms and passing timing checks. Among the 312 paired
natural cases, the true next onset within 100 ms was recovered 297
times with early B versus 309 with delayed B. Seven apparent
continuations disappeared and none appeared. Among 1,029 true endings
per placement, neither condition produced a false continuation in the
eligible pairs. The median shift among recovered calls was zero.
This favorable subset omits cases lost when the streams overlap.

Run `run.py` with the project BirdNET Python on Linux, using existing
0139 material. [Full design](PLAN.md) and [level breakdown](results.json).

**What changed.** Measure which examples survive the detector as well
as timing on survivors. Repeat with the timings and levels seen in the
American Crow study.
