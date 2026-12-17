# 0328 · When a known bird calls, does the sound of the call decide whether another bird answers?

Written and committed before any link between a call and what followed it was
computed. Looked at so far: the label tables, how many calls each bird has, how
many openings are followed by another bird, by the same bird or by nobody, and
how long the recordings are. No sound has been measured.

## Why this data

Every test here of what a call *does* has lacked one thing: who called.
0119 inferred callers from a crowd score, 0320 could not tell the caller from
the listeners. A public dataset (origin recorded in `data/`) has 28.5 hours of
two captive rook colonies, 22 named birds, with every vocalisation timed and
the caller written down by an observer who watched the birds. Its authors
published on repertoires. Their paper does not analyse who answers whom, so
this does not repeat it. Rooks are *Corvus* but not crows: a positive is a
lead for crows, not a fact about them.

## Definitions

- **Opening.** A call (not song) by a named bird after at least 5 s with no
  label of any kind. Openings overlapped by another label are dropped, because
  the second bird's sound would be in the clip.
- **Answer.** The next label, within 5 s of the opening's end, is a call by
  another named bird or a chorus label ("several at once").
- **Ended without an answer.** The opener calls again first, an unidentified
  bird or a song starts, the file ends, or 5 s pass.
- **Fair comparison.** An answered opening is compared only with openings by
  the *same bird in the same recording* that had lasted at least as long with
  neither an answer nor a further call. This fixes caller, microphone, place,
  day and weather, and stops "the bird called again" from counting as
  "nobody cared".
- **Score.** The share of those comparisons in which the answered call has the
  higher score, averaged over answered openings. Chance is 0.5.

Counts: 1,215 openings in colony A, 277 answered; 423 in colony B, 102
answered. 350 answered openings have a fair comparison, from 21 birds.

## Who is held out

Colony A birds are ranked by number of usable answers and dealt ABBA.

- **Development, 8 birds:** Gigi, Balbo, Brain, Pomme, Elie, Osiris, Tom,
  Braad. 129 answers.
- **Held out, 14 birds:** Bashir, Merlin, Jolene, Feisty, Jonas, Kafka,
  Siobhan and all 7 colony B birds. 221 answers.

Settings are chosen on development birds, each scored by a rule trained on the
other development birds. The choice is committed. Then each held-out bird is
scored once by the frozen recipe trained on every *other* bird. A bird never
trains its own rule. The two halves share an aviary and listeners in
colony A. Colony B alone is reported next to the total.

## Measurements

The clip is exactly the labelled call, on the channel where it stands highest
above the second before it, cut out, faded, set to one level and centred in
silence. Three representations compete on development:

1. about 20 measurements of shape: length, pitch, harmonicity, noisiness,
   spectrum in 10 bands with the background subtracted, roughness, attack;
2. a BirdNET embedding;
3. both.

Each with three ridge strengths. The rule is a linear score fitted on
differences between answered calls and their fair comparisons.

**Removed first**, by regression inside the training birds: level above
background, background level, time since the last sound in the aviary, labels by
others, by the caller and of song in the last 60 s, and the observer's note of
what the caller was doing (alone, beside another, at a nest, flying, begging,
unseen, unmarked). The note "in Pls" is stripped because it may describe what
followed.

**Place control.** One second ending 0.3 s before the call, same channel, same
treatment, same recipe including training.

## Primary test and bar

Score of the sound rule on the 14 held-out birds. It passes only if all hold:

1. score at least 0.56;
2. lower end of the 95% interval above 0.50, taking the wider of a bootstrap
   over birds and a bootstrap over recordings;
3. p < 0.05, shuffling scores among the openings of one bird in one recording;
4. it beats the place control, with the lower end of a one-sided 95% bootstrap
   interval for the difference above zero.

Random scores with the real event times have a standard deviation of about
0.023 here, so a true score of 0.57 to 0.58 should be found four times in five.
Smaller effects could be missed. Holding 1 to 3 but not 4 is reported as not
passed.

## Instrument checks, before the held-out score

- The same clips must name the caller across recordings better than background.
- Planted answers: keep the real openings and times, let the chance of an
  answer depend on one measured property of the call, and run the whole
  recipe. Report how often the bar is met at several sizes, and at zero.

## Secondary tests, from labels alone, Holm-corrected together

The unit is the bird. p from sign flips over birds, interval from a bootstrap
over birds. All 22 birds, both colonies shown separately.

- **S1. Are openings answered at all?** Chance that another bird calls within
  2 s of the opening, against the same stretch of other quiet gaps in the same
  recording within 10 minutes that had lasted as long with nobody calling. A
  shared trigger could still start both birds.
- **S2. Does an answer change what the opener does next?** Chance that the
  opener calls within 5 s of a named bird's answer, against its openings in the
  same recording that had waited as long unanswered. General excitement is
  estimated by how much the same bird's calling rises after a call by others
  when it had itself been silent for 30 s, and subtracted in a second line.
  An opener's call hidden in a chorus label is counted once as a call and once
  as not.
- **S3. Does the usual companion answer?** The observer's shorthand names the
  neighbour. Mutual top companions: Bashir–Gigi, Jolene–Osiris, Jonas–Merlin,
  Kafka–Pomme, Elie–Tom, Leo–Cassandra, Bussell–Fry. The companion's share of
  named answers, against its share of all calls by other named birds in the
  same recording outside the answer windows.
- **S4. Do sequences slow when one bird is known to make every call?** This
  project's firmest finding rests on recordings where the caller could change.
  Runs of four or more calls by one named bird, silent gaps of at most 1 s, no
  other label inside. Share with a longer last than first onset interval, ties
  half. Also whether the same bird's next run opens faster than the last one
  ended.

## Sensitivity, reported whatever the result

Any other bird within 5 s whether or not the opener called again; named
answers only; openings near an observer's note of an outside disturbance left
out; colony A rule on colony B; the score of the removed covariates alone,
and of loudness alone.

## What each outcome would mean

- **Pass.** Listeners' answers depend on how a call sounds and not only on who
  called, where, or how loudly. The next step is the same test on crows, with
  the properties that carried it.
- **Fail with S1 clear.** Birds answer, and the sound of a single call does not
  say when. The project should put its effort into who calls, who is near and
  what happened just before, and stop looking for an "answer me" sound in
  single calls at this size of effect.
- **Fail with S1 unclear.** These labels cannot see answers and say nothing
  about sound.

## Limits known now

Two captive colonies. One observer timed the calls, named the callers partly by
ear and heard the answers. The situation shorthand has no published key. An
answer is only a sound. Nobody played these calls back, so even a pass is a
correlation.

---

*Wording only, after scoring: the two colonies' place names were replaced by
letters. Nothing else in this plan was changed since commit b79ac5b3.*
