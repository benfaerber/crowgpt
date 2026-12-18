# 0525 · Picking out a second voice with four microphones

**1,433 of 1,637** pairs (87.5%) put the larger spatial
residual on the clip with overlapping marks. This is a
new test of the [0522 rule](../0522-microphones-only/)
on groups of three or four birds. No body sensor,
video or individual recognition enters the score.

[Plan](PLAN.md) · [Results](results.json) · [Code](group_overlap.py)

| Group | Pairs | Four mics | First two | First mic level | First mic entropy |
|---|---:|---:|---:|---:|---:|
| A | 888 | 788 | 743 | 722 | 498 |
| B | 728 | 628 | 609 | 548 | 409 |
| C | 21 | 17 | 15 | 11 | 14 |

A and B met the 70% target. C lacked 30 pairs. The
first mic's RMS alone scores 78.3%, a warning that the
examples differ in strength. Giving each mic unit
standard deviation before computing the residual still
gives 1,447 correct. The residual scores 174/195 within
recording, 754/855 within date, 615/699 with the same
named caller and 964/1,103 with lengths within 3%.
For each date with at least 30 matched examples it
scores at least 83%. These are overlapping subsets.
A rank comparison uses both clips. It does not tell us
how to classify a lone clip.

### One clip at a time

Use the fixed 0.0686043 cutoff from [0523](../0523-flagging-an-overlap/)
on **all eligible examples**, even those without a
match. The different balance of false alarms here
illustrates how hard it is to transfer one cutoff.

| Group | Flagged overlaps | Flagged controls | AUC |
|---|---:|---:|---:|
| A | 925 / 1,142 | 139 / 948 | .872 |
| B | 733 / 1,007 | 120 / 933 | .854 |
| C | 10 / 21 | 74 / 1,017 | .830 |

### Reproduction

Run `python run.py` with the [0524](../0524-whose-voice-overlaps/)
inputs, the companion waveforms and the 3,072 main
WAVs selected by the plan. Marked intervals that share
time directly or through a chain form one episode.
Take the first qualifying companion event per episode.
Require ≥20 ms shared with a different bird. Controls
come from the main sample with a clear margin of over
10 ms. After removing 244 samples from each end, require
768 samples. Of 2,172 and 2,901 candidates this leaves
2,170 and 2,898 clips. Check floating point format,
channel count and sample length against the time marks.
Match without replacement within group, preferring
same recording then same day under the duration rule.

For each frequency from 700 to 3,200 Hz, form the
microphone covariance over overlapping 512-sample Hann
windows with a 128-sample hop. Take the fraction of
energy left after the strongest component at each
frequency, pooling energies before division. Reflections,
movement, other noises and changing calls also add
energy outside that component.

**What changed.** The spatial score transfers as a way
to prioritize possible mixtures for review. The two
arms still come from different tables, and 1,326 of
the matched positives share at least half their
duration. Test short intrusions within the main table
before relying on this screen there.
