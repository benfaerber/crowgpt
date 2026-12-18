# 0381 · A listener cue in the pattern of voice and silence?

**The primary spectral model scored 53.7% and missed its targets.**
A secondary timing model scored **61.6%** with pairs of possible
listeners weighted equally. It survived two shuffles that tested the
highest of eleven scores, but its interval resampling whole weeks
included chance. Treat this as a lead.

[Plan](PLAN.md) · [Scores](results.json) · [Secondary check](CHECKS.md)
· [All eleven rules](checks.json) · [Matching design](../0380-which-listener/README.md)

## Same question, several possible clues

Each example is a pair of interactions about 2½ minutes apart at the
median. The same caller addressed two different bats. Which of the two
sounds went with which recipient? The model gets 250 ms of audio per
recording, starting at the first automatic voice detection. We used
only encounters where the animals were already present and both stayed.
Test callers and blocks of dates were excluded from each fit.

The 960 recordings from a different group than the pilot contributed
555 comparisons, of which 505 had sufficient training support. All
files matched the selection, hashes, size checks and valid sample
bounds. No primary window was duplicated or digitally clipped.
The 505 comparisons represent **ten pairs of possible recipients in
one five-bat group**. Each pair has equal weight. The data cannot
tell us which individual produced every part of the sound.

| Input | Pairs equal | Pooled | Pairs above half |
|---|---:|---:|---:|
| **Spectral energy, 250 ms** | **53.7%** | 56.4% | 6 |
| First 40 ms | 45.2% | 47.5% | 4 |
| First 100 ms | 51.6% | 49.1% | 5 |
| Timing | **61.6%** | 58.4% | 8 |
| Level | 53.5% | 52.7% | 6 |
| Timing with level | 57.2% | 56.2% | 7 |
| Spectra after removing timing and level | 52.9% | 50.9% | 6 |
| Total detected time | 55.7% | 57.2% | 7 |
| First detected length | 46.8% | 49.1% | 2 |
| Recording clock | 46.8% | 50.7% | 4 |
| Longer to the more frequent recipient | 59.1% | 60.2% | 9 |

A ridge regression was fit on within-caller differences for each
pair of possible recipients. All scales and the nuisance regression
were fitted on training comparisons alone. The last four rules
are from 0380. More often addressed means by other callers in
the training period. That is a measure of recorded interactions.

## Primary checks

The spectral model had 285 wins. The 95% interval on 2,000 refitted
week samples was 41.5–63.8%. The paired difference from detected
duration was −2.0 points (−13.7 to +10.7). Synchronized date reversals
gave p = .1762 and shuffling measurements among distinct recordings by
caller and date gave p = .1895. Results for the 316 comparisons
supporting earlier-only training and 457 comparisons at least five
seconds apart were 52.3% and 51.9% respectively.

Of 960 files, 910 had 100 ms of audio ending 20 ms before the first
voice mark. Requiring this in both recordings and enough eligible
training examples left 420 comparisons. The pre-onset score was
43.8%, compared with 51.5% using the main measurement on the same
training and test data and 56.2% using the original main predictions
on those test rows.

## How much should we trust the timing result?

The detector gives voice boundaries. From them compute total time,
number of segments, first length and occupied time in each of ten
25 ms bins. This model never sees a frequency, pitch or spectrum.
With the same ridge procedure its caller results were 19/31, 35/55,
132/220, 27/54 and 82/145. Omitting each possible recipient in turn
gave 58.4–64.0% on the remaining pairs. Requiring a five-second gap
gave 62.8%, restricting to five minutes gave 57.0%, and training
on earlier dates only gave 70.2%. The last figure was only **57.0%**
when pooling all 316 comparisons. Some listener pairs have very few
eligible trials.

After seeing this score we tested the maximum over all eleven rules
above, applying the same shuffles to all and refitting on each draw.
The date test gave p = .0028 alone and **.0210** for the maximum over
rules (9,999 draws). Within-caller-day reassignments gave .0035 and
**.0205** (1,999 draws). The second test moves the clock with the
record, conditional on a matching rule that used clock time. The
adjustment covers this table only. See the [check plan](CHECKS.md).

A 10,000-draw refitted week interval gave **47.3–67.5%** for timing
and −6.5 to +14.9 points for the gain over duration. In 139 draws at
least one pair was missing. Shuffling by day tests a particular null
and may miss serial dependence across dates. The week resampling
preserves more of that dependence. The evidence thresholds in both
plans were missed.

## Reproduce

```sh
d=experiments/0381-who-hears-it
py=pipelines/representation/.venv-birdnet/bin/python
"$py" "$d/voices.py"
"$py" "$d/run.py"
"$py" "$d/compare_rules.py"
"$py" -m pytest -q "$d"
```

## What changed

Include the temporal distribution of detected sound as a control
in recipient studies. The interaction might sound different for
reasons as simple as another animal moving or responding. These data
do not establish naming, a particular call type, or even which bat
made every sound in the window.
