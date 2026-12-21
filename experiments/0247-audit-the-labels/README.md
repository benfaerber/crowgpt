# 0247 · Are the age and time labels a shortcut?

**Age alone is a serious alternative explanation.** In the 15 files
used to test the [first](../0243-learn-from-gestures/README.md) and
[second](../0245-second-gesture-model/README.md) gesture fits, the
age code alone ranks .832. Holding it constant gives encouraging but
imprecise results. The evidence favors keeping the original timestamps.
[Plan](PLAN.md) · [Results](results.json) · [Timing follow-up](TIMING.md) ·
[Timing results](timing.json)

## Age and count

On reviewed calling seconds, 169/194 begging examples have age code
2, versus 34/2,030 other calls. Keep the integer strata without
assuming an exact age or a field observation independent of sound.
The original audio reviews can have several labels at once. Excluding
24 begging marks with another call-type flag leaves ten files with both
conditions. The table averages ranks within cells, then by recordist.

| Comparison | Recordists | First model | Second model | Level |
|---|---:|---:|---:|---:|
| Within file | 15 | .809 | .748 | .562 |
| File and age code | 6 | .740 | .754 | .534 |
| File, age code and count code | 5 | .908 | .925 | .594 |
| File, remove overlaps | 10 | .871 | .771 | .480 |
| Same recordist | 38 | .859 | .869 | .511 |
| Same recordist and age code | 12 | .754 | .754 | .383 |
| Same recordist, age and month | 10 | .791 | .793 | .460 |

The within-file, age-matched check gives only 50 pairs in six files,
and 95% intervals .435–.928 and .442–.939. Across files of the same
recordist and age code those intervals are .570–.905 and .561–.916.
An age code can be inaccurate or deduced from hearing a call. Holding
it fixed still permits a change of individual. See the much smaller
known-bird test in 0245.

## Decoder and alignment

From the beginning of every file, read exactly the second in the
label, then resample as in 0242. Of 2,761 excerpts, 2,727 agree bit for
bit with the original seek-based extraction. All chose the same
450 ms start, with waveform cosine at least .9999998. The MP3 decoder
logged errors on the larger pass. In the 15 mixed files, all 140
excerpt hashes were exact, including five background excerpts. A
second decoder from time zero gave minimum 8 kHz cosine .9999997
and the same file ranks. A check for aligned waveforms over .95
absolute correlation found 11 pairs from two other recording IDs
of the same recordist. It cannot detect all crops or edits.

Shifting all marks together from −5 to +5 s leaves 12 mixed files
with both labels on common support. Both models ranked higher at
+2 s (.802 and .783) than at zero (.775 and .699). This prompted
an independent timing check. Exclude the 15 mixed files, use every
remaining reviewed second that allows all shifts, and give equal
weight to recordings per recordist. For fits using human labels,
hold out each test recordist's entire hash fold (one of five).

For 127 begging seconds in 68 remaining files from 58 recordists,
**both gesture scores, both human-trained models and level peak at
zero**. Against +2 s the first two improve by .096 (.061–.133)
and .096 (.061–.134). The reviewed score improves by 1.09
(.55–1.65) and level by 4.48 dB (2.75–6.25). All peak at zero
again for 65 isolated begging marks. The effect is also present
for other calls. A deliberately chosen second is likely to be
especially audible. The test validates the nominal time index
across files. It cannot establish a response time, distinguish
a single call from a bout, or settle individual mislabeled files.

Run `decode_check.py`, `run.py`, `neighborhood.py`, `timing.py`
in the representation BirdNET environment after 0245. The per-file
cache in `parts` is for this fixed version of the corpus and labels.

**What changed.** Retain the original clock and require a control
for age or a within-bird comparison for future claims about vocal
state. Keep the within-file result as a transfer test.
