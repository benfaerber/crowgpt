# 0323 · What changes in the calling when another crow lands nearby?

**Nothing we could detect, and the test could only have seen a large change.**
In 67 filmed arrivals from 61 people, a crow coming to rest beside another was
followed by neither more nor less calling than matched moments when nobody
arrived: a difference of -0.06 on a scale from -1 to +1 (95% interval -0.23 to
+0.13, p = 0.49). The calls were about 3 dB quieter afterwards, but three
people supply over half of that, it is absent inside the same clips, and it
shrinks to 0.6 dB (p = 0.70) when calls are counted without the species
filter, so it is a weak lead and not a finding. **The raptor question could not be tested:** of 58
raptor entries in the index, one was a raptor arriving, with no crow calls.

*Changed by the audit (`AUDIT.md`): the first sentence and its numbers stand.
The words on the species filter are new, and "a lead" became "a weak lead".*

`PLAN.md` was committed before any strip was looked at, and the marks
(`labels.json`) before any sound was measured at the marked times.

## Main result

`shift = (after - before) / (after + before)` over nine seconds each side of
the landing, less the mean of the 20 most similar quiet moments from other
people's clips. One person, one vote.

| | Arrivals | People | After arrivals | Quiet moments | Difference | 95% interval | p |
|---|---:|---:|---:|---:|---:|---|---:|
| **Calls after against before** | 67 | 61 | -0.14 | -0.09 | **-0.06** | -0.23 to +0.13 | 0.49 |

The bar was p < 0.05, an interval clear of zero, a difference of 0.10 and 40
people. Only the number of people was met.

In calls: after a quiet moment there were about 0.84 calls for each one before
it, after an arrival about 0.75. The interval runs from roughly 40% fewer to
30% more calls than at a quiet moment.

**The upper end is too tight.** On mixtures with a known answer the counter
recovers only 43 to 77% of a real rise when a second bird's calls are added,
because overlapping calls hide one another. A true rise of 0.2 to 0.3, which is
one and a half to nearly two times the calls, could be hiding here.

## The events

| Strips read by eye, muted | Strips | Verified |
|---|---:|---:|
| Candidate arrivals | 144 (115 people) | 69 (63 people) |
| Decoys, quiet moments | 36 | 0 |
| Raptor entries, the whole index | 58 | 1 |

Of the 69, 44 flew in, 21 walked in, and 26 had food or a person in view. Two
had fewer than two calls around them and drop out. Thirty strips read a second
time under new numbers gave the same verified-or-not answer on 29 (kappa 0.93),
with times at most 0.4 s apart. Both readings were by the same reader.

About half of the index's candidates (69 of 144) were real arrivals. Most
"raptor entries" had no raptor (38 of 58); 14 were film cuts, birds already in
view or similar, 4 were the camera turning onto the bird, 1 was unclear.

## Planned checks

| | Arrivals | People | Difference | 95% interval | p |
|---|---:|---:|---:|---|---:|
| No person heard | 65 | 59 | -0.10 | -0.27 to +0.08 | 0.26 |
| No food or person seen | 41 | 39 | -0.10 | -0.30 to +0.10 | 0.36 |
| One bird joined by another | 31 | 30 | -0.01 | -0.26 to +0.26 | 0.96 |
| Newcomer flew in | 43 | 40 | -0.06 | -0.29 to +0.18 | 0.55 |
| Calls on both sides | 41 | 37 | +0.07 | -0.03 to +0.18 | 0.17 |
| Background no louder after | 54 | 51 | -0.11 | -0.31 to +0.08 | 0.20 |
| The other call counter | 67 | 61 | -0.06 | -0.23 to +0.12 | 0.46 |
| Against quiet moments in the same clip | 27 | 24 | +0.19 | -0.12 to +0.50 | 0.27 |
| First half of people | 30 | 27 | +0.06 | -0.22 to +0.32 | 0.66 |
| Second half of people | 37 | 34 | -0.14 | -0.38 to +0.08 | 0.20 |

The background did not change (+0.1 dB, -0.7 to +0.9), and calling did not
build up in the last three seconds before a landing (+0.11, -0.07 to +0.29,
p = 0.21).

## How the calls sounded

Median after less median before, 41 arrivals of 37 people with calls on both
sides, against quiet moments that also had both.

| | Difference | 95% interval | p | p, corrected for four |
|---|---:|---|---:|---:|
| Width at half height | -4 ms | -20 to +12 | 0.63 | 1.00 |
| Pitch | +23 Hz | -119 to +163 | 0.72 | 1.00 |
| Harmonic share | -0.03 | -0.07 to +0.00 | 0.10 | 0.31 |
| **Level** | **-3.3 dB** | -5.9 to -1.0 | 0.006 | **0.025** |

Level passes its planned correction. Follow-ups, **none of them planned**:

| Level, after less before | People | Difference | 95% interval |
|---|---:|---:|---|
| Middle person, not the mean | 37 | -1.5 dB | |
| Without the three largest falls | 34 | -1.5 dB | |
| First half of people | 17 | -5.5 dB | -10.4 to -1.2 |
| Second half of people | 20 | -1.4 dB | -3.3 to +0.4 |
| Above that side's background | 37 | -3.4 dB | -6.1 to -0.9 |
| Against quiet moments in the same clip | 13 | -0.1 dB | -2.9 to +2.8 |
| Audit: species filter at 0.05, not 0.25 | 42 | -2.3 dB | -5.5 to +0.8 |
| Audit: no species filter | 56 | -0.6 dB | -3.6 to +2.5 |

The plan also promised the other three measures with loudness taken out. They
were computed and left out of this page: width +3 ms (p = 0.67), pitch +31 Hz
(p = 0.63), harmonic share -0.02 (p = 0.22).

Crows calling more softly beside company would give this. So would the loudest
bird, the one nearest the microphone, falling silent while farther ones carry
on, or the newcomer calling loudly on its way in. This design cannot tell those
apart.

## Limits

- **It cannot say who called.** The newcomer may be the caller, and birds
  outside the picture are heard too. "No change" may be one bird calling less
  and another more.
- Arrivals are what somebody chose to film and post, often beside food.
- Crow species were not checked, and several are mixed.
- Nine seconds a side. A slower response would be missed.
- **The counter drops some plain calls.** It listens only in 3 s windows BirdNET
  calls crow, and missed some clear calls outside them. The audit's recounts
  with a looser filter and with none still show no change in calling.
- One reader, who was also the analyst. The audit's second reader accepted 68
  of the 69 arrivals, and the result held. The strips carried no sound and no hint
  of which were decoys.

## Departures from the plan

1. While typing up the first reading, 20 of the marks for strips A109 to A144
   were entered wrongly. They were put back to the recorded readings before
   anything was frozen or heard.
2. The planned p-value for the same-clip check swaps an arrival for one of its
   own quiet moments. Fourteen of the 27 arrivals have only one, so that p
   (0.0002) meant nothing. It was replaced, after seeing it, by flipping the
   signs of people's differences (0.27). The main test has 20 moments for every
   arrival and is not affected.
3. The follow-ups on level, the medians and the "without three" figures were
   added after seeing the results.
4. The plan's mixture table came from an earlier list of candidate moments.
   `mixtures-summary.json` is a re-run on the final list with 90 pairs. It
   shows the same faults: a rise is under-measured, and a louder background
   turns into a false fall, though a smaller one than in the plan's table.

## Running it

`run.py score` rebuilds `results.json` from the frozen marks and stored calls.
`run.py` alone starts from the video index. The marks are the one step done by
eye.

## What changed

No claim that crows call more, less or differently when company arrives should
be made from this footage. The index's raptor entries should not be used as
events at all, since 1 of 58 was one; a raptor test needs its own footage.
`moments.py` is worth keeping: about half of its most crow-like candidates with
calls were real arrivals, where 0131's take-off finder reached 27%, and the 69
timed arrivals can be used again. The quieter calls after a landing are worth one fresh test on new
people, with level declared as the only measure and the caller identified.
