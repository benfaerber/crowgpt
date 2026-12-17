# 0327 · Can sound alone tell a flying caller from a perched one, on fresh recordings?

Written and committed before any recording was fetched, decoded or scored.
Only written remarks have been read so far.

## The premise, corrected

The task described 7,221 *Corvus* recordings from Xeno-canto that were never
downloaded. The database does mark them so. About 5,625 of them nevertheless have
a file under `data/species/`, fetched separately to train call-type heads.
Some of those were also used in 0276 and in the named-crow series. The other
1,596 have never been on this machine. This gives two tiers:

- **Never fetched.** Nobody here has had the audio.
- **On disk, never asked this question.** No flight-against-perched test has
  used them. 0128 drew only on rows marked downloaded.

Both tiers are sealed for this question. The primary test uses both and the
README reports each one. No model trained in this project on either tier is
used. BirdNET, which supplies one candidate representation, was trained by
others on public archives and may have heard some of them as species examples.
It was not given flight labels.

## Labels, from text alone

`witnesses.py` picks remarks that mention movement or posture in any of several
languages, sets aside any that mention begging or young birds, shuffles them
and prints the text without species field, recordist, tag, date or number.
One AI reader labels each distinct wording:

- **motion**: `F` the calling bird or birds were flying; `P` perched, standing
  or on the ground; `B` both, or a change part way; `U` not stated, unclear,
  or not about the caller.
- **party**: `1` one caller, `M` several, `U` not stated.
- **context**: `A` if the remark reports a raptor, mobbing, alarm, a fight or a
  reaction to people. Otherwise `-`.

"Flight call" as a bare name for a sound is `U`, because the recordist may have
named it by ear. It is `F` when the text also says that the birds were flying,
passing, arriving, leaving or heading somewhere. The same reader labels the
corpus remarks the same way for training. Both label files are committed
before the audio is fetched.

## Who is in

- `F` against `P`, context `-`. `B`, `U` and `A` take no part in the primary.
- At most 12 recordings per person, species and class, by hash order.
- Duplicate decoded audio is removed, within the fresh set and against the
  training set. Audio is read for at most the first 90 s.
- Training uses corpus recordings marked downloaded, from people who supply
  no fresh `F` or `P` recording.

## Measurement

48 kHz mono. BirdNET finds 3 s windows with a crow or raven at 0.25 or above.
Windows that also hold another species at 0.05 or above are used only when no
clean one exists. 0103's segmenter finds single calls of 80 to 700 ms. Keep the
eight clearest that have at least 0.1 s clear on both sides where possible.
Each call is cut out, centred in silence and embedded, and gets 0103's 44
measurements. A recording is the mean over its calls. Species, remark, tag, place
and date never enter a feature vector.

**Background.** From the same recording, up to eight stretches of the same
lengths as its calls, drawn from the quietest places at least 0.3 s from any
segmented call and outside crow windows where possible. They are scaled to the
same level as the calls and get identical processing.

**Detector check.** Calls of known length are laid into crow-free background
at 0 to 24 dB above it. This gives recall and the error in measured duration
at each level, before the duration test is read.

## The frozen rule

Candidates, judged on the corpus only by five folds grouped by person:

1. 15 timbre-free measurements from 0103.
2. All 44 measurements.
3. BirdNET embedding of isolated calls, averaged.
4. 2 and 3 together.

Each is a standardised logistic regression with C in {0.001, 0.01, 0.1}, with
and without first regressing out call level above background and the
probability that several crows are calling (0109). Each species gives
equal total weight to its two classes, and each person equal weight within
them, so the species alone cannot predict the class. The setting with the
highest development score on the primary statistic below is refitted on all
training recordings, saved, hashed and committed. The fresh set is then scored
once.

## Primary test

**Statistic.** The chance that a flying recording outscores a perched one of
the same species whose calls stand within 6 dB of the same height above
background. Each person has equal weight within a species and class. Ties
count half.

**Interval and p.** 2,000 bootstraps over people. One-sided permutation, 2,000
draws: within a species, the labels of people who supplied one class are
shuffled among those people, and people who supplied both have theirs shuffled
among their own recordings.

**Bar, all three parts:**

1. At least 0.65, with the lower 95% bound above 0.5 and p below 0.05.
2. The same rule applied to background from the same recordings scores lower,
   with a 95% interval for the difference above zero.
3. A rule of the same kind trained on background from the training recordings
   and tested on fresh background also scores lower than the call rule.

At least 15 people per class must remain after matching. Otherwise the verdict
is "underpowered" whatever the score.

| Outcome | Meaning |
|---|---|
| All three | The caller's movement is in the call itself. Worth a flight field in the analyzer and a fixed-microphone test. |
| Part 1 only | Recordings of flying birds differ, and the call is not shown to be the reason. No product use. |
| Interval covers 0.5 and stays below 0.65 | A real null for archive audio. Retire the 0.68 to 0.70 lead from 0128. |
| Interval covers 0.5 and 0.65 | Underpowered. |

## Second test, declared now

**Calls in flight are shorter.** Width at half height, median over calls,
the same pairs, weights, interval and permutation, one-sided at 0.05. The 0103
onset-to-offset duration is reported beside it. It counts only if the detector
check shows that a 6 dB level difference moves the measured width by less than
the effect.

## Also reported, without a verdict

- The raw score without level matching, and level alone as a score.
- Each tier, each species with at least five people per class, and remarks
  that name one caller.
- Within-person comparison for people who supplied both classes.
- 0128's frozen choice of representation, when it is not the one picked.
- Leaving out each of the three largest contributors.

## Audio

The project crawler is run with its own `DATA_DIR` inside this experiment's
data folder, one query per recording number. Its ordinary mode refreshes
existing rows in `data/corvid.db` as well as marking downloads, so it is not
pointed there. Its rate-limit folder is linked to the shared one, so that this
download and any other on the machine share one budget.
