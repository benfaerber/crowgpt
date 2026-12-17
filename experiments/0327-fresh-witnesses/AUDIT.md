# Audit of 0327

**Verdict: stands.** My own code gives the same score, 0.722 (0.598 to 0.850).
The README's headline needs no correction: recordings of flying birds differ
from recordings of perched ones, and the caller's voice is not shown to be the
reason. Three points are sharper than the README had them.

1. **The missed background bar was mostly a lack of power.** At the gap seen,
   0.149, part 2 had a 45% chance of passing. It needed a true gap of 0.23 for
   an 80% chance. In the larger training corpus, out of fold, calls beat the
   same rule on background by 0.215 (0.122 to 0.305).
2. **The background was cut from the quietest moments of each file.** In 52% of
   recordings at least one piece came from the first or last second, often an
   editor's fade. With background at the file's ordinary level, a rule trained
   on background alone scored 0.682 (0.553 to 0.804) on the sealed set, against
   0.719 for calls. No verdict changes, but the planned part 3 margin of 0.07
   falls to 0.04.
3. **Distance explains roughly a third of the score gap on the sealed set**,
   with a range from none to three quarters (0.29, 0.00 to 0.74). In the corpus
   it is 0.56 (0.28 to 0.84). The README showed that distance could do this but
   not how much farther the flying birds sounded.

Points 1 to 3 are exploratory. They were chosen after the sealed score was known.

## Order of work

- PLAN.md was committed at 20:06:02 and has not changed. Fresh labels followed
  at 20:07:29, and the first download at 20:09:09.
- The rule was saved at 20:30:03 and committed at 20:30:15. The sealed results
  were written at 20:30:51. The stored rule matches the committed hash.
- `results.json` has one commit. `data/corvid.db` was not written that day.
- The README lists its departures. I found no unlisted one that affects a score.

## Recomputed from the cached calls

`audit.py` imports none of the author's modules. It reads the stored
coefficients without loading the author's class, and scores pair by pair.

| Quantity | Author | Audit |
|---|---:|---:|
| Calls, frozen rule | 0.722 (0.604 to 0.846) | 0.722 (0.598 to 0.850) |
| Permutation p | 0.0005 (2,000 draws) | 0.001 (1,000 draws, the smallest possible) |
| Rule refitted from scratch | | 0.722, correlation 1.000 with the frozen one |
| Calls re-embedded from raw audio | | 0.722, cosine 1.000 with the cache |
| Background, same rule | 0.569 | 0.569 |
| Calls minus background | +0.149 (-0.013 to 0.305) | +0.149 (-0.006 to 0.309) |
| Calls minus background, background rule | +0.073 (-0.060 to 0.216) | +0.075 (-0.070 to 0.225) |
| Narrower calls in flight | 0.590 (0.443 to 0.710) | 0.590 (0.438 to 0.724) |
| Shorter calls, onset to offset | 0.615 (0.483 to 0.728) | 0.615 (0.489 to 0.732) |

## Attempts to break it

| Threat | Test | Result |
|---|---|---|
| Wrong labels | 85 remarks re-read blind, by another AI reader | 58 of 60 flying or perched labels agreed. The other two I called unclear. None was reversed. |
| Same person in training and test | Names compared without initials | One person, one training recording. Without it: 0.722 |
| Duplicate audio | Best match between single calls across the split | Highest cosine 0.990. The close matches I listed join different dates and often different species, so they look like generic faint calls. One pair shares species, day and country under two names, but the audio differs (0.878). Without it: 0.722 |
| One person carries it | Leave out each person | 0.705 to 0.757 |
| Any rule would score well | 200 rules trained on shuffled labels | mean 0.529, 95% within 0.412 to 0.648, none reached 0.722 |
| Loudness | Pairs within 1, 2 and 3 dB | 0.715, 0.712, 0.702 |
| Crowd size | Pairs alike in the several-caller score | 0.705 (0.554 to 0.860). Crowd score alone: 0.563 |
| Recording length | Pairs within half a doubling | 0.729. Length alone: 0.376, flying recordings are shorter |
| Number of calls cut | Pairs within one call | 0.724 |
| Call duration | Pairs within a quarter doubling | 0.743 |
| Country | Pairs from the same country | 0.728 (0.523 to 0.906) |
| Continent | Pairs from the same side of the Atlantic | 0.689 (0.560 to 0.831) |
| Unusual sounds from perched birds | Only recordings tagged call or flight call | 0.735 (0.585 to 0.882) |
| Ravens | Without Common Raven | 0.677 (0.530 to 0.832) |
| Raw examples | 20 spectrograms, 10 per class | All 20 show plausible crow or raven calls where the cutter marked them. One raven (101590) is faint under insect noise, and one rook (609369) has a cut that looks like a knock. Spectrograms cannot show that the bird was flying. One background piece lay in a fade, which led to point 2. |

The perched side is thin. Weighted as the score weights them, its 51 people
count as about 26, and 12 raven recordists carry almost half of the total.

## Distance

- **Narrow band repeated.** 500 to 2500 Hz scored 0.603 (0.464 to 0.753), or
  0.119 below the full rule (0.038 to 0.211). Telling several callers from one,
  a task of similar difficulty, lost nothing in the same band (0.651 to 0.647).
  So the drop is not simply BirdNET failing on narrow sound, a doubt the README
  raised. Treble really carries the flight cue.
- **How much farther?** A gauge trained on simulated air read flying calls as
  farther, by 21 units on the sealed set (-7 to 49) and 38 in the corpus (20 to
  56). With real background left in place, 50 m of extra air reads as 26 units
  and 100 m as 43. That is how the shares in point 3 were reached.
- **Taking the distance direction out of the rule** left 0.677 to 0.707. This
  is weak evidence, because 100 m over real background still moved those rules
  by 25 to 49% of their gap.
- **Forcing every recording to one average spectrum** left 0.631 (0.501 to
  0.767) on the sealed set and 0.705 (0.632 to 0.770) in the corpus.

The gauge reads any dull recording as a distant one, so a dull microphone also
counts. The calibration used 71 loud perched recordings.

## What this does not settle

- A rule trained on ordinary-level background scored 0.682 here, but 0.482 when
  trained only on the 242 recordings where every call is known. Calls trained
  on the same 242 scored 0.658. Some of the 0.682 may be uncut distant calls.
- Among pairs with alike background, calls scored 0.613 (0.421 to 0.819), which
  is too wide to read.
- Corpus folds were also used to choose the rule's settings, so their gaps are
  slightly flattering.

## Files

`audit.py` writes `audit.json`. `audit_sound.py`, `audit_ground.py` and
`audit_far.py` re-embed audio, and `audit_report.py` scores it into
`audit-sound.json`.
