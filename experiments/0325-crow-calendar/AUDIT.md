# Audit of 0325

2026-12-16 · by a second agent that did not run the experiment · [audit.py](audit.py) ·
[audit_audio.py](audit_audio.py) · [audit.json](audit.json)

**Verdict: weakened. "Not shown" holds, but the lead left beside it was described wrongly.**

* The main number is right and the planned test did fail.
* The test was too small to say "no". It needed a true change of about 18 ms
  on a 190 ms caw to succeed four times in five.
* The lead is not about breeding. Autumn calls were as long as breeding-season
  calls. What stands out is that *winter* calls are shorter.
* The "three groups of people" were not separate. About 100 people in the
  second archive are also in the Macaulay set under another name, 28 of them
  among the 107 who carry its season test. Removing them does not weaken the
  lead.

The README headline was corrected for the last three points.

## 1. Order of work

| Commit | Time | Holds |
|---|---|---|
| f32adbb | 20:34:52 | Plan and code, no outcome |
| 40c5119 | 20:42:56 | Development results, failed control, amendment |
| 49715b9 | 20:49:19 | Held-out and second archive |

The plan came first and its text has not changed since. The commit it replaced
(ba4b6d6) differs only in `catalog.py`, as reported. Calls had been measured
before the plan was committed, by code that reads no date. `results.json` was
written at 20:46, after the amendment. Git cannot show that nobody looked
earlier.

Promised and missing from the README:

* The **pooled estimate** from the amendment: +0.18 units (0.08 to 0.28),
  p = 0.0005, over all three sets. It leans on development people, and some
  people are in it twice.
* The **smallest effect that could have been seen**, which the plan asked for
  if the interval was wide. See section 4.
* The **one-crow recordings**: +0.08, +0.09 and +0.24 (development, held-out,
  second archive). The first two are smaller than the main result and neither
  is clear of zero.

## 2. The main number, recomputed

The inclusion rules, day averages, six-day cap, regression, bootstrap and
shuffle were written again from the plan, without the author's code.

| Duration, breeding minus winter | Author | Audit |
|---|---:|---:|
| Recordings / calls kept | 8,200 / 81,333 | 8,200 / 81,333 |
| Development | +0.137 | +0.137 (−0.029, 0.318), p = 0.11 |
| **Held-out** | **+0.144 (−0.035, 0.324), p = 0.106** | **+0.144 (−0.033, 0.321), p = 0.103** |
| Second archive | +0.269 | +0.269 (0.098, 0.449), p = 0.006 |
| Pitch at dawn, held-out | −0.020 | −0.020 (−0.257, 0.224), p = 0.83 |

The failed positive control also reproduces: the begging score rose by 21, 19
and 20 points in crow windows and by 19, 13 and 7 in crow-free ones.

## 3. Ways it could be wrong

### The same people in two archives: found

The second archive was cleared of Macaulay people by matching names. Many use a
real name in one and a username in the other. I matched recordings instead: same
date, within half a degree, and the same run of gaps between calls to within
11 ms.

* 277 pairs of recordings matched, from 102 second-archive people (40 also in
  development, 62 in held-out).
* Of 40 pairs opened, 39 had level curves correlating above 0.8 (median 0.998).
  Mismatched pairs gave a median of 0.28 and none above 0.8.
* One pair in 40 may be a false match. Against that, the method only catches
  people who posted the same recording twice, so the true overlap is probably
  larger.

| Duration, breeding minus winter | People | Effect | p |
|---|---:|---:|---:|
| Second archive as published | 107 | +0.27 (0.10, 0.45) | 0.006 |
| Second archive, new people only | 79 | +0.33 (0.12, 0.54) | 0.005 |
| Held-out + second, each person once | 185 | +0.22 (0.09, 0.36) | 0.0006 |
| All three, each person once | 301 | +0.18 (0.08, 0.29) | 0.0008 |

### Is it breeding, or just not winter?

The same test, with other parts of the year.

| Duration | Held-out | Second, new people | All, each person once |
|---|---:|---:|---:|
| Breeding − winter | +0.14 (−0.03, 0.32) | +0.33 (0.12, 0.54) | +0.18 (0.08, 0.29) |
| Autumn − winter | +0.08 (−0.14, 0.28) | +0.21 (−0.10, 0.54) | +0.16 (0.03, 0.30) |
| Summer, screened − winter | +0.04 (−0.19, 0.31) | +0.23 (−0.05, 0.52) | +0.20 (0.05, 0.35) |
| **Breeding − autumn** | −0.03 (−0.23, 0.18) | +0.16 (−0.14, 0.44) | **−0.02 (−0.14, 0.10)** |
| Pre-laying − autumn | −0.06 (−0.28, 0.18) | +0.10 (−0.26, 0.43) | −0.04 (−0.19, 0.10) |

So "caws are longer before laying" is the wrong name for the lead. "Caws are
shorter in winter" fits better. One caution: autumn and summer may hold young
birds the begging score missed, and young birds' calls are longer. These
comparisons were chosen after the results were known.

### Labels that should show nothing

Odd against even days, odd against even months, and odd against even winters, in
held-out, new second-archive people and everyone: nine tests, smallest p 0.055.
Early against late breeding season gave nothing either. Early against late
winter gave +0.19 in held-out and −0.33 in the second archive (p = 0.02). The
signs disagree, so this is either chance or a winter that is not one steady
baseline.

### The call finder, noise and echo

* **A known change comes through.** 140 held-out recordings played 7% slower
  (0.098 log2) measured 0.085 ± 0.010 longer.
* **Noise matters, but in the wrong direction.** Adding 6 dB of a recording's own
  background made its calls measure 0.19 ± 0.06 units *longer*. Breeding-season
  calls stood 0.6 to 1.0 dB further above background than winter ones, which
  would make them look slightly shorter.
* **Echo does not explain it.** On loud calls, adjusting for how slowly the
  sound dies away left the held-out difference at +0.28 (0.09, 0.48). In
  held-out people breeding-season sounds did die away more slowly (p = 0.04).
* **Width measured 6 dB down** instead of 10 gave +0.31 in both held-out and new
  second-archive people, on loud calls only. 15 dB down was too noisy to use.

### One person, or one file type

Leaving out any single person moves the held-out estimate only between +0.12
and +0.18. Comparing only within the same person and file format in the second
archive gives +0.27 (0.08, 0.47).

## 4. Could it have found a real effect?

I shuffled the seasons inside each held-out person, added a known difference,
and scored 200 such sets by the plan.

| True difference (units) | About, on a 190 ms caw | p < 0.05 | Passes the planned rule |
|---:|---:|---:|---:|
| 0 | 0 ms | 2% | 0% |
| 0.137 (the development estimate) | 9 ms | 29% | 22% |
| 0.20 (the bar) | 14 ms | 58% | 44% |
| 0.25 | 17 ms | 79% | 69% |
| 0.30 | 21 ms | 94% | 88% |

The smallest effect found four times in five is **0.25 units (18 ms)**, or 0.28
(19 ms) if it must also clear the 0.20 bar. If development was right about the
size, the planned test had about a one in five chance of passing. This null is
**underpowered**, not a "no".

The README's "170 new people to see 0.20 units" is true only for p < 0.05. If the
0.20 bar is kept, a true 0.20 passes about half the time with any number of
people.

## 5. Looking at the recordings

48 spectrogram panels (46 recordings), a winter and a breeding-season one from each of 24
randomly drawn pairings, half held-out and half second archive. **All 46 show crow
caws** where the finder marked them. A few marks are wrong: one 745 ms "call" is
a caw run together with a burst of noise, one 85 ms "call" is a click, two marks
cover two calls each, and several caws are cut short. Median lengths absorb most
of this, less well where a recording has only two or three calls. The sheets are
in the data folder under `audit-sheets/`.

## What I did not check

The sun times beyond a rough look (under 1% of clock times fall in deep night),
the embedding classifier, the begging score against observers' age marks, and
the transplant mixes, which I read but did not rerun.
