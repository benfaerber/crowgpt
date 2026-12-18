# 0366 · Can a single call distinguish the context marks?

**No consistent difference in spectral shape across birds.** A
contrast learned on different individuals and different dates
ranked the C-marked call above the A-marked call 47.8% of the time.
The main test failed. The received level did differ, though that
result weakened after controlling for position.

[Plan](PLAN.md) · [Scores](results.json) · [Level checks](levels.json)
· [Codes and their limits](../0365-context-marks/README.md)

Use 728 A and 1,068 C calls in 58 strata of the same individual,
recording and event suffix. Ignore the meaning of the capitals after
the C. All 23,175 possible pairings of opposite codes within those
strata reuse calls. Weight strata by nA × nC / (nA + nC), then
average equally across 17 birds.

| Contrast | Score | By date | One-sided p | Holm p, controls |
|---|---:|---:|---:|---:|
| **Spectrum and embedding** | 47.8% | 53.9% | .670 | |
| Nearest unlabelled audio | 42.8% | 46.6% | .870 | .870 |
| Microphones and levels | 63.3% | 54.0% | .006 | .025 |
| Duration | 51.4% | 51.8% | .356 | .712 |
| Directly choose the quieter call as C | 62.4% | 52.9% | .012 | .036 |

For each test bird and date, remove both from training. Standardize
features on the remaining matched examples and equalize the scale of
the two feature blocks. Form a mean contrast per training bird, scale
it to unit length and average across those birds. Project both test
calls onto that direction. Treat ties as half. The direct level rule
requires no training. Compare to 19,999 sign patterns swapping A and
C together for each individual, including in training. Because the
mean contrast is linear and the normalization unchanged, swapping
a bird exactly reverses its column in the projection. A test verifies
this against explicit refits. Shared recordings or activities can
violate independence of sign flips.

Spectral scores were 44.8% in A's colony and 57.5% in B's, from 13
and four birds. Training on the other colony alone gave 52.3% pooled.
Matching the strongest microphone gave 49.2%, matching stable arrival
delays to 0.5 ms gave 48.9%, and requiring 300 ms clearance gave 56.4%.

## Does the received level tell us how loudly the bird called?

**No.** We measure the strongest channel after filtering. Distance,
orientation and shielding affect the level received by a microphone.
Across birds C was 0.71 dB quieter on average. Across dates it was
0.47 dB louder. Swapping the codes by date instead of by individual
gave p = .352 for the ranking.

| Additional comparison | Birds | Comparisons | C quieter | Mean C minus A |
|---|---:|---:|---:|---:|
| Same strongest channel | 17 | 20,494 | 62.5% | −0.70 dB |
| Stable delay within 0.5 ms | 15 | 7,247 | 57.0% | −0.09 dB |
| Both | 15 | 6,797 | 57.6% | −0.10 dB |
| Both and within one minute | 10 | 479 | 58.0% | +0.11 dB |
| First marked call after 3 s without an eligible mark by that bird | 17 | 4,186 | 62.8% | −0.41 dB |

These are follow-ups. Restricted comparisons retain the original
per-pair weights within each focal bird, renormalized after selection.
Position checks lose some birds and many calls.

## Additional recordings

[Measurements on ten additional dates](additional.json) yielded
161 usable calls from 12 birds on nine dates. There were 271
comparisons. The acoustic score was 53.8% (p = .351), with six
birds above half. Background scored 49.4%, the level and microphone
model 50.5%, and duration 34.2%. Picking the quieter call reached
60.9% (uncorrected p = .145). These data leave both the code key
and the sound difference unresolved. The same file includes the
[0365 delay contrast](../0365-context-marks/README.md). Run
`additional.py` after the separate extraction in 0364.

## Reproduce

Run after 0343 and 0364. The additional-date script requires 0358's
audio and the separate 0364 measurements of those recordings.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0366-sound-in-company
"$py" -m pytest -q "$d"
"$py" "$d/run.py"
"$py" "$d/audit.py"
```

**What changed.** The recorded level is an instructive shortcut for
this task. We do not have evidence for a stable call-shape distinction
or a validated meaning for these context codes.
