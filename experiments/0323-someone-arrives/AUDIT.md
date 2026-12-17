# Audit of 0323

**Verdict: the main result stands, and the loudness lead is weaker than
written.** My own code gives the same number, -0.056 (-0.233 to +0.132,
p = 0.51), for 67 arrivals and 61 people. Crows landing beside others were not
followed by a change in calling that this test could detect. I changed one
sentence of the README's opening, on loudness.

1. **"About 3 dB quieter" depends on how calls are picked.** Calls are counted
   only in 3 s windows BirdNET gives a crow at 0.25 or more. At 0.05 the fall is
   -2.3 dB (-5.5 to +0.8, p = 0.065). With no filter it is -0.6 dB (-3.6 to
   +2.5, p = 0.70). On the same 41 arrivals, the fall without the filter is
   -1.9 dB (p = 0.16). The unfiltered count also takes in sounds that are not
   crows, so this weakens the lead without disproving it.
2. **The test could see calling halve or double, and little less.** It catches
   a halving 92% of the time and a doubling 90%, but a rise of one half only
   18%, because overlapping calls hide each other. The README already says the
   upper end is too tight.
3. **The filter drops plain calls.** The README did not say so. The null holds
   without it: -0.004 (-0.120 to +0.118).

## Order of work

- PLAN.md was committed at 21:15:40 and has not changed. The marks were saved
  at 21:22:25 and committed at 21:22:31. The first sound at the marked times was
  saved at 21:22:59, and the results at 21:26:29.
- The README lists its departures. One was missing: the plan promised the sound
  measures with loudness taken out. They were computed but not reported. All
  three are null (p = 0.22 or more), and the README now gives them.

## Recomputed

`audit.py` shares no code with the author's scoring. It reads the frozen marks
and the stored calls.

| Quantity | Author | Audit |
|---|---:|---:|
| Arrivals, people | 67, 61 | 67, 61 |
| After arrivals, quiet moments | -0.142, -0.086 | -0.142, -0.086 |
| Difference | -0.056 (-0.233 to +0.127) | -0.056 (-0.233 to +0.132) |
| p | 0.49 | 0.51 |
| Level | -3.3 dB (-5.9 to -1.0), p = 0.006 | -3.3 dB (-6.1 to -0.9), p = 0.006 |

## A second reading of the strips

I read all 180 strips before opening any of the author's marks. My reading is
in `audit-marks.txt`. Both readers are AI models.

| | |
|---|---:|
| Arrivals the author verified | 69 |
| Of those, accepted by me | 68 (A010 I called unclear) |
| Decoys marked as arrivals, by either | 0 of 36 |
| Accepted only by me | 25 |
| Same answer on a strip | 86%, kappa 0.71 |
| Times within 0.45 s | 67 of 68 (A061 is 1.6 s apart) |

The README's kappa of 0.93 was one reader twice. Of the 25 only I accepted, the
author also saw an arrival in 8, but left them out by his rule, mostly because
the bird being joined was an eagle or owl. The other 17 are real disagreements.

| Arrivals used | Arrivals | People | Difference | 95% interval | p |
|---|---:|---:|---:|---|---:|
| **Both readers accept** | 66 | 60 | -0.050 | -0.231 to +0.129 | 0.56 |
| Everything I accept, at my times | 90 | 76 | -0.034 | -0.197 to +0.131 | 0.65 |
| Those, with no raptor being joined | 80 | 69 | -0.040 | -0.220 to +0.145 | 0.61 |

I also looked at all 58 raptor strips before opening their marks, but did not
write down a mark for each. I saw one clean arrival, R047, an eagle landing on a
nest, and one arguable one, R037. This agrees with "1 of 58".

## Attempts to break it

| Threat | Test | Result |
|---|---|---|
| The sounds are not crows | 16 random arrivals drawn as spectrograms with the counted calls marked | The sounds look like crow calls, and most marks sit on one. Several excerpts have clear calls the filter missed. |
| Miscounted calls | 28 other excerpts counted by eye, with nothing marked and the moment hidden | 336 calls by eye, 287 by the counter. The shifts correlate at 0.78. Of 10 excerpts the counter had calling on one side only, 3 had calls on both. |
| The filter hides an effect | Recount at 0.05, and with no filter | -0.077 (-0.240 to +0.092) and -0.004 (-0.120 to +0.118). By eye, the unfiltered count is less accurate (0.62). |
| Biased matching | Quiet moments stand in for the arrivals, 300 times | Mean -0.011, and p < 0.05 in 5%, as it should be |
| Ordinary chance | The real result against 20,000 sets of stand-ins | p = 0.64 |
| Wrong time would do as well | False moments 4.75 s early and late | +0.05 (p = 0.64) and +0.10 (p = 0.36) |
| A short response | 3 s each side | -0.18 (-0.40 to +0.04), p = 0.08, 50 people. The closest thing to an effect, and not planned. |
| Few calls make noisy shifts | Six calls or more | +0.023 (-0.172 to +0.213) |
| Quiet moments from other kinds of clip | Only clips that had a candidate arrival, then only the rest | +0.023 and -0.080, both null |
| Reposted audio | Waveforms of all excerpts lined up in pairs | One repost the author missed: two quiet moments under two names. Without one copy: -0.052. No arrival matched anything (highest 0.15, against 0.88 for the repost). |

A repost with changed speed or added music would escape the last check.

## What it could have seen

A known change was put into stand-in arrivals, 300 times each. "Found" means
the plan's whole bar was passed.

| True change in calls afterwards | Found, perfect counter | Found, counter that loses overlapping calls |
|---|---:|---:|
| None | 4% | |
| Cut to 75% | 33% | |
| Cut to 60% | 70% | |
| Cut to 50% | 92% | |
| Up by half | 77% | 18% |
| Doubled | 100% | 90% |

The last column keeps 72% of calls, which returns about 65% of a doubling. The
author's mixtures returned 43 to 77%, so the true figure could be worse.

## What this does not settle

- Everything here except the recomputed numbers was chosen after the result was
  known. The 3 s window is one of many looks.
- I counted the 28 excerpts after seeing the recounts, but before opening the
  list of which excerpt was which.
- My first stand-in test gave 15% false alarms. It had wrongly removed the
  stand-ins' own people from the quiet moments. The table uses the corrected
  test.
- Nothing here tells the newcomer's calls from the other bird's.

## Files

`audit_sound.py` recounts the calls and looks for reposts. `audit.py` scores
everything into `audit.json`. `audit-onsets.txt` holds the calls counted by eye.
