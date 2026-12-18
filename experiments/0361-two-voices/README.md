# 0361 · Hearing two voices in a shared call

**A single-voice classifier got both names right in 98 of 383
overlapping intervals.** A more constrained comparison worked much
better. When two clips from one recording had one bird in common
and we supplied the two alternative companions, the model assigned
the companions correctly roughly 91% of the time in both colonies.

[Plan](PLAN.md) · [Results](results.json) · [Additional checks](audit.json)
· [Where the two names came from](../0360-overlapping-birds/README.md)

These are different questions. The second supplies a shortlist and
requires two clips. It is not 91% recognition from a single overlap.

## Both names from one interval

The observer marked inseparable sounds and listed their participants.
Use all two-name intervals 160–2,000 ms long in the 24 available
recordings, leaving at least 50 ms between the interval and any other
label or file edge. The listener knows the interval and that it
contains two named birds. It learns only from individually attributed
calls on **other dates** with at least 50 ms clearance. No social
features or real pair examples in training.

Use the loudest channel. Compute the same normalized spectral features
and bird embedding as in [0343](../0343-voice-check/README.md), and
return the two best scores from a single-voice logistic model.

| Colony | Dates | Pairs to choose from | Neither name | One name | Both names | Both, by date | Within-date shuffle |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 9 | 105 | 29 | 191 | 68 | 25.3% | 5.1% |
| B | 8 | 21 | 10 | 55 | 30 | 33.2% | 12.3% |
| Pooled | 17 | | 39 | 246 | **98** | **29.0%** | **8.5%** |

Counting all intervals equally gives 25.6% exact. Giving each date
equal weight gives 29.0% (95% interval 21.9–37.6%, resampling whole
dates within colony). Uniform guessing gives 2.7% by date. Shuffling
whole two-bird tags within dates 19,999 times preserved exact pair
frequencies. None reached the observed score, p = .00005 with one
added. The main comparison passed its plan.

| Same target, by date | A | B | Combined |
|---|---:|---:|---:|
| Full interval, strongest channel | 25.3% | 33.2% | 29.0% |
| Average across channels, full and first and last 300 ms | 20.7% | 37.2% | 28.4% |
| One-second guard for training voices | 13.7% | 28.9% | 20.8% |
| Microphone and channel levels | 1.5% | 10.6% | 5.8% |
| Duration and its powers | 0.2% | 16.1% | 7.7% |
| Nearby unlabelled sound | 3.0% | 3.3% | 3.2% |

For paired gains over level and duration the lower date bounds were
+15.0 and +16.5 points. Nearby sound used the closest eligible 160 ms
on the same channel, within 15 s, with 300 ms clearance. It can come
from later in the recording. All 383 had such a sample. Two overlaps
in A contained a bird with no training call and stayed in the denominator.

**Recognizing partners was particularly hard.** Only 11/71 in A and
0/20 in B were fully correct for mate pairs, against 57/217 and 30/75
for other pairs. In A exactly 61/165 same-sex overlaps and 7/123
mixed-sex overlaps were right. In B these counts were 13/34 and 17/61.
A 300 ms guard around the test interval left 18/84 and 12/28 correct.
The primary classifier often gives two names that fit the more
prominent voice.

## One bird held in common

Suppose two intervals are labelled A+B and A+C. Compare how much
more likely B is than C in each recording excerpt and assign B to the
higher one. A fixed preference for B cancels. Average within recording
and common bird, then over files per bird and birds equally. Half
credit for ties. The same intervals recur many times. There are 2,712
comparisons across 282 clips for 15 common birds in A and 278 across
91 clips for seven common birds in B.

| Correct assignment of B and C | A | B |
|---|---:|---:|
| Full sound | 90.8% | 91.5% |
| Alternatives of the same sex | 92.9% | 82.6% |
| Same strongest channel | 90.2% | 94.3% |
| Duration only, all comparisons | 73.4% | 48.5% |
| Levels only, all comparisons | 65.2% | 69.2% |
| Background only, all comparisons | 55.0% | 45.4% |

All 22 common birds had scores above half, some with very few cases.
The advantage may include a voice that dominated just one clip, a
position change, or a difference in call timing. The 91% does not
show the listener extracted a quiet second voice during simultaneous
sound.

## Follow-up checks

* Require the common bird to be the model's top vote on **both** clips.
  Scores fell to 80.9% and 77.8% (557 and 89 comparisons). This measures
  the classifier's preference, not the physical level of the two voices.
* Also require alternatives of the same sex, the same strongest channel
  and interval lengths within a factor of 1.25. Only 69 and 13 cases
  remain. Scores were 67.1% and 57.4%, with level alone at 57.6% and
  90.7%. That subset gives limited evidence for voice.
* Replace each test clip with the nearest individually labelled call
  of the common bird in that file within one minute, requiring distinct
  substitutes. With real overlaps on those cases, scores were 93.9%
  and 94.0%. With substitutes scored by the same classifier, 53.0%
  and 48.5% (1,687 and 153 comparisons).

The recording and the observer supplied the answer key in every test.
Even a merged interval can contain portions with only one bird sounding.
There is no separated source track for either bird.

## Reproduce

Run after 0343, with the 0356 audio subset in place. The last two
steps use the saved predictions.

```sh
py=pipelines/representation/.venv-birdnet/bin/python
d=experiments/0361-two-voices
"$py" -m pytest -q "$d"
"$py" "$d/double.py"
"$py" "$d/classify.py"
"$py" "$d/run.py"
"$py" "$d/audit.py"
```

**What changed.** Don't discard all group audio when studying
individuals. The labels retain usable acoustic information even with
the usual companion controlled. A single-voice model still struggles
to return both names, particularly for actual mates.
