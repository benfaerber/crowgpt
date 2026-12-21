# 0246 · Rising pitch in a run of calls?

**The second day fell short of the planned test.** At one American
Crow nest the typical direction of pitch change appeared to reverse
at two time scales. Estimated harmonic spacing often decreased
during a single burst and increased over several successive bursts.
There were just six test clusters. Whether one bird, several birds
or changing mixtures caused this is unresolved.

[Plan](PLAN.md) · [Day-two decision](LOCK.md) · [Numbers](results.json)

## Two sessions, one setting

Two consecutive Macaulay Library recordings on July 6 and 7, 2019,
have notes mentioning young begging and adult calls. The two decoded
channels agree sample for sample throughout both recordings, which
rules out spatial separation by stereo. They contain 581 and 1,155
frames of exact zero respectively and no 450 ms analysis windows
below −90 dB. Median local background levels in the measurement band
differ by almost 9 dB. No location, caller identity or age is inferred
from a score. The recordings were used for 0110, so that detector
was excluded. Neither appears in the human-reviewed labels for 0242.

Explore the earlier day first. Find bursts with locally high
1.1–4.1 kHz power and a positive nearby 0242 begging score. Estimate
spacing in 5 ms steps with the harmonic comb of 0250. Restrict to
245–420 Hz with a fit threshold, then take a median for each burst.
Runs require five measured bursts, gaps up to 750 ms and at least
one nearby score above 1. Cluster runs separated by at most 30 s.
For each pair within each run, give one point if the later burst
is higher, half for ties. Average by run within cluster, then give
each cluster one vote. See LOCK.md for the full specification.

| Quantity | Development | Test |
|---|---:|---:|
| Hours | 1.93 | 3.55 |
| Scored windows | 69,655 | 127,768 |
| Eligible bursts | 459 | 472 |
| Qualifying runs | 12 | 10 |
| Bursts in runs with spacing / total | 125 / 132 | 67 / 70 |
| Clusters | 5 | 6 |
| Positive / tied / negative clusters | 5 / 0 / 0 | 4 / 1 / 1 |
| Rank of later spacing | .669 | .630 |
| Later half minus earlier half of run | +13.52 Hz | +10.92 Hz |
| Second half minus first half within burst | −7.34 Hz | −6.01 Hz |

The sole test used sign flips of the six cluster deviations from .5.
The one-sided p = .0625 missed .05. The simple sign test gave .1875.
The cluster bootstrap interval of .509–.753 is fragile with six units.
Omitting one cluster at a time gave .580–.678. The corresponding
bootstrap interval in Hz across runs was −2.89 to +28.65 and within
bursts −10.61 to −1.67. These are repeat observations in one setting.

## Why the result remains uncertain

* Autocorrelation in roughly the same band agreed within 15 Hz for
  64/67 measured test bursts and yielded rank .616. Allowing other
  octaves gave 52/67 and rank .492. Some strong even harmonics make
  a doubled estimate plausible. At times overlapping calls are visible.
* Adjacent bursts gave .581 and nonadjacent .655. Removing the first
  and last burst gave .512 on day two versus .664 on day one. Mean
  level fell across test runs, rank .277. Matching level within
  1 dB gave .549. Also matching duration within 50 ms gave .377 in
  four remaining clusters. A stricter fit threshold gave .588.
* Cyclically shifting pitch sequences within runs gave a nominal
  p = .026 on day two. This treats runs as independently rotatable
  and assumes a stationary phase. The planned cluster test stands.
  Results for different gaps, baseline thresholds and run sizes are
  in results.json.
* Initial exploration also considered changes in rate, prolonged
  endings, spectral balance, nearby loud calls and possible alternating
  sources. Only six prolonged bursts occurred in qualifying runs on
  day two. No loud adult-like score above the chosen cut occurred in
  or within 10 s of any qualifying run on either day. This screen
  could easily miss quiet adults. Nothing here identifies a visit,
  a transfer, or an answer from another bird.

Run nest.py, then run.py in the representation environment. Generated
audio, features and diagnostic spectrograms remain local. The search
and threshold choices on day one make that day exploratory.

**What changed.** Take both time scales to other recordings and test
how often ordinary calls do the same thing. Do not use the supposed
rise to interpret a nest interaction.
