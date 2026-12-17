# Audit of 0321

**The conclusion stands: no difference between raptors and songbirds was
found, and the sample is too small to rule out a modest one.** Two things
said around it did not hold, and the README was changed:

* "Crows called 45% less" is an average of log ratios, not of calling. The
  calling rate itself fell 31% after raptors and 32% after the matched
  songbirds. A random moment with no new bird gives 37% on the log scale and
  18% in calling rate, because only recordings where crows were already
  calling were kept.
* The test is weaker than stated. It could find 45% fewer calls or twice as
  many four times in five, not 40% fewer or 70% more.

Scripts: [audit.py](audit.py) scores, sharing no code with the original.
[audit_audio.py](audit_audio.py) makes the new measurements and reuses the
original sound finder and mixer. Numbers: [audit.json](audit.json).

## Order of work

The plan was committed at 20:08, its amendments at 20:20, the counter at
22:42 and the frozen review at 23:50:14. The raptor measurement started at
23:50:23 and measured all 114 events from nothing. Results came at 23:57. The
scoring code did not change after the freeze. The README matches the plan and
lists its departures, except that it does not say how many mixtures were
dropped (below). The plan's last note is stamped 23:55 but was committed at
23:50, a clock slip.

## Checks

| Check | Result |
|---|---|
| Primary, rewritten from the cached sounds | -0.0309, 41 events, 36 people, p = 0.85. Exact match |
| Same test, 300 matching orders | median -0.056, range -0.135 to +0.013. The published order is at the mild end |
| Best possible matching | -0.045 (-0.413 to +0.286) |
| No person on both sides (11 people were) | +0.039 (-0.356 to +0.402) |
| Ratio of mean calling rates, raptor over songbird | 1.01 (0.74 to 1.35) |
| Placebo time: first against second half of before | +0.02 (-0.47 to +0.53), nothing, as it should be |
| Duplicates | No two raptor events share a place and day. Four people give two or three events, averaged within person |

**Does the counter miss quiet caws?** Yes. Its threshold comes from the loud
caws before the onset. Recording 24735 is scored 29 caws to 0, and 31170 4 to
0, while the spectrograms show crows still calling, only quieter. These are
two of the largest falls. Every event was counted again with other gates:

| Gate set from | Difference | 95% interval | p |
|---|---:|---:|---:|
| Before, as published, on the recount | -0.003 | -0.360 to +0.301 | 0.98 |
| After | +0.045 | -0.210 to +0.304 | 0.78 |
| Both sides | -0.020 | -0.370 to +0.295 | 0.91 |
| Anything 8 dB over the quieter side | +0.060 | -0.217 to +0.339 | 0.70 |

The first row differs a little from the published number because the recount
used one frequency band, not two, to find the new bird's calls. The fault
adds noise and does not hide an effect. It does not explain the
shared fall either, which stays near -0.5 under every gate.

**Would a real change show through a raptor's calls?** Half of the later caws
were erased from the audio, then a raptor was mixed in. The known change was
-0.569 and the counter reported -0.509 (-0.559 to -0.458) in 87 mixtures, so
it sees about nine tenths of a real change.

**Power.** Songbird events took the raptor role, with a known share of later
caws removed or added, 300 rounds each:

| True rate | x0.75 | x0.6 | x0.55 | x0.5 | x1.25 | x1.5 | x1.7 | x2 | x2.5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Found | 25% | 73% | 84% | 94% | 19% | 39% | 59% | 78% | 97% |

With no change it fired 3% of the time. The README's figures treated the log
score as the true change, but the 0.5 added to each count shrinks it. Raptor
events also vary more than songbird events, so this table is slightly kind. A
quarter fewer calls would need about 160 people and a quarter more about 310.

**Where does the shared fall come from?**

| Onset | People | Log change | Mean rate after / before |
|---|---:|---:|---:|
| Random time, no new bird | 257 | -0.46 (-0.58 to -0.34) | 0.82 (0.75 to 0.90) |
| Songbird mixed in from the first second, found late | 31 | -0.58 (-0.91 to -0.27) | 0.63 (0.48 to 0.81) |
| Raptor mixed in from the first second, found late | 29 | -0.65 (-0.97 to -0.35) | 0.62 (0.48 to 0.77) |
| Real songbird | 254 | -0.52 (-0.62 to -0.42) | 0.72 (0.67 to 0.78) |
| Real raptor | 36 | -0.59 (-0.94 to -0.28) | 0.69 (0.51 to 0.91) |

Selection alone gives most of it on the log scale and over half of it in
calling rate. Being found in a lull can supply the rest, and does so about
equally for both kinds of bird, so the songbird comparison looks fair. Only
about 30 people stand behind each of those two rows. Raptors
less random times is -0.13 (-0.51 to +0.19), again nothing. The original
mixtures showed only -0.14 to -0.18 because the bird was added at a random
moment to recordings full of crows.

**Are the events what they say?** All 41 spectrograms were drawn again with
the whole before and after, and 15 matched songbird events.

* A sound that fits the named raptor is there in 39 of 41. 14523 (buzzard)
  and 28713 (Bald Eagle) are doubtful.
* In 13002 the same buzzard call is visible 8 seconds before the onset, and
  in 14523 from the first seconds. 19310 (Golden Eagle) is probably the same.
  The review looked only at earlier windows scoring 0.1 to 0.2. These scored
  less.
* Without those three: -0.024 (-0.364 to +0.301). Without the two miscounts
  as well: +0.074 (-0.223 to +0.358). These were picked after seeing the
  counts, so they only show that the result does not hang on them.
* At least 2 of the 15 songbirds were already singing. "First heard" there
  means first detected.
* Notes on 6 of the 41 mention mobbing or chasing, so those crows knew.

## What is still open

* The masking check rests on the easier mixtures. Of 72 raptor mixtures that
  were detected, 28 were dropped: 19 mostly covered by the raptor, 9 with too
  few caws. The raptor covers 39% of the time after the onset in the mixtures
  and 12% in real events, so the dropped cases are rarer in the real data.
* Onset confidence is not well matched: 0.92 for raptors, 0.85 for songbirds.
* This audit's look at the panels was by eye and not blind to the counts.
* One scoring run of this audit lasted 14 seconds without its thread limit,
  and short scoring runs sometimes ran beside the three workers.
