# 0515 · No convincing two-tag match in the ten hours

The best candidate involved **different sites**, including
in a search restricted to very short windows around marked
calls. No pair met the joint standard. There may be little
or no simultaneous coverage of this particular sample.

[Plan](PLAN.md) · [All pairs and controls](results.json)

## Two frequency bands

Compare the ten hours from 0508. At one site two recorders
each contributed two hours (files 1–2 and 3–4). This gives
four candidates to capture the same moment on two tags,
among 45 possible file pairs.

At 50 frames/s use 40 ms Hann windows, pooling into 100 Hz
bands after resampling to 12.5 kHz. Take log power and
subtract a local .62 s running mean then the frame average
in each half (500–3,000 and 3,000–5,500 Hz). Clip residuals
at ±3, remove column means and normalize rows with a floor.
For all lags with ≥120 s overlap, sum cross products across
time and frequency and divide by square root of overlapping
frames. Standardize across lags. Search the lower band,
check the upper within ±100 ms of its winning lag.

| Pair | Rank | Low | High at candidate | Best offset in low, s | Best offset in high, s |
|---|---:|---:|---:|---:|---:|
| 1, 10 (other site) | 1 | 5.71 | 2.03 | +1154.54 | −1470.90 |
| 2, 4 | 3 | 5.22 | 1.98 | +3209.14 | +3151.10 |
| 2, 3 | 15 | 4.74 | 1.34 | −944.86 | −1179.88 |
| 1, 4 | 18 | 4.71 | 1.34 | +1639.26 | −1737.48 |
| 1, 3 | 28 | 4.56 | .90 | +2239.94 | −2057.30 |

Neither band reached the required eight standard deviations
at a selected lag. Averaging 11 neighboring lag scores did
not recover a match (best lower band 6.51, same winner).
These are thresholds for a search over dependent scores.

## If the shared episode was short

* For each file pair find the offset where most marked
  positive onsets of similar length (≤120 ms difference)
  coincide within ±40 ms. For the four candidates the
  counts ranged from 7 to 23. Their largest upper-band
  score near these offsets was 1.97.
* Exploratory. Try every pair of marked onsets, searching
  ±120 ms in a two-second patch. Score the weaker of the
  two band cosines. Require the same lag within 100 ms
  in another pair separated by ≥10 seconds in the first
  file, then rank by the weaker match. Again 1 and 10
  led (.262), ahead of 1 and 4 (.164). Similar rhythm and
  spectra can mimic a match.

## A planted delay

Take two five-minute segments from different sites. Mix
in the same five eight-second portions of a third tag
at a known delay of 13 seconds, scaled to a fraction
of the local RMS in each. At equal levels the scan found
the delay in both bands (12.61 and 10.86) with multiple
ten-second blocks contributing. At .3× RMS it found the
right shift but missed threshold (5.29 and 3.01). At .1×
the best shift was wrong. Searching around known example
times got the right delay at .3× and a weaker match
100 ms off at .1×. Distance, clock drift, movement and
short encounters can make this test miss shared sounds.

Run `python run.py` with the 0511 environment. Offsets
in the JSON are frames unless noted. Positive means
the second file has the event later. Block starts in
`top` and patch times `first` and `second` are in seconds.

**What changed.** Do not infer a caller from a second
recording in these hours. Test a setting with known
simultaneous sensor channels.
