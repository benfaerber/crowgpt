# Audit of 0322

**The main number is right and no hush was found, but the test was about half
as sharp as the README said, and the alarm half is an open question, not a
"no".** Three things were changed in the README:

* A third to a half of the counted "notes" are not songbirds. They are clicks,
  handling noise and other animals, and they would carry on if every songbird
  stopped. A real full hush would show as a change of about -0.27 to -0.57, not
  -0.93. What is ruled out is a full hush after more than about one bout in
  four to nine, not one in fourteen.
* The plan names BirdNET's songbird score as the second reading. The README
  gave it for question 1 and left it out for question 2. There it leans towards
  *less* songbird after alarm-like calls: -0.18 (-0.37 to +0.02), p = 0.08.
  That is not a finding, but "alarm-like calls did no more" was too strong.
* "Songbirds in these recordings cannot serve as a judge" does not follow from
  a result that the plan's own rule calls underpowered.

Scripts: [audit.py](audit.py) and [audit_power.py](audit_power.py) score and
share no code with the original. [audit_sheets.py](audit_sheets.py) draws the
blind sheets and reuses the original note counter, since that is what it
checks. Numbers: [audit.json](audit.json).

## Order of work

The plan was committed at 00:06:57, the instruments and the frozen measure at
01:06:22, and a bug fix at 01:07:28. The American Crow moments were written at
01:35 and the results committed at 01:40. The only change to the scoring after
that is the dropped not-a-number rows, which the README states. The plan's last
note is stamped 01:25 but was committed at 01:07, a clock slip. Not said in the
README: 327 of the 480 added-crow mixtures gave no number (126 had no bout that
fitted, 101 bouts were not found, 100 failed a later rule).

## Checks

| Check | Result |
|---|---|
| Primary, rewritten from the cached moments | +0.042 (-0.043 to +0.126), p = 0.34, 182 and 142 people. Published: +0.042 (-0.043 to +0.128), 183 and 142 |
| Question 2, rewritten | +0.013 (-0.107 to +0.136), 182 people. Published: +0.017 (-0.105 to +0.142) |
| Placebo: same test where no songbird is named at all | +0.008 (-0.082 to +0.099), 296 and 213 people. Nothing, as it should be |
| Recordings copied between people | 13 removed, the same number. Dropping look-alikes down to a match of 0.93, 0.90 and 0.87 gives +0.047, +0.061 and +0.087, none clear of zero |
| One person left out at a time | +0.030 to +0.052 |
| People split at random into two halves | +0.057 and +0.026 |
| Faint crow and background, alarm-like less other bouts | +0.0005 (p = 0.66) and +0.10 dB (p = 0.65) |

**Are the events real?** Yes. In the 16 full-length bouts drawn, the caws are
crows and all edges sit on them. Songbirds are plain in most and very faint in
two or three.

**Is a "note" a songbird?** Often not.

| Notes a second, six-second sides | Before | After |
|---|---:|---:|
| Bouts with a named songbird | 1.05 | 1.09 |
| Bouts where BirdNET names no songbird at 0.1 or more | 0.55 | 0.55 |

Inside one recording, seconds with no named songbird still hold 63% (55 to 72%)
of the notes of seconds with one. Some of those are birds BirdNET did not name,
so 48 sides were drawn without labels, half of each kind, and read before the
key was opened. In the kept bouts 82 of 121 counted notes looked like birds
(68%). In the others 36 of 79 did, 23 of them in one recording. The rest were
mostly clicks. One reader, reading images, so take this as rough.

The original check erased *everything* above the background from 1.5 kHz up,
clicks included. That is why it gave -0.93.

**How big would a real hush look?** Songbirds were silenced after a share of the
real bouts, in three ways, with before and after first swapped at random so that
nothing else differs.

| Share of bouts hushed | 0% | 10% | 20% | 30% | 50% | 100%: change |
|---|---:|---:|---:|---:|---:|---:|
| Everything removed (the README's way) | 2% | 56% | 99% | 100% | 100% | -1.00 |
| Bird share as read by eye | 2% | 28% | 68% | 96% | 100% | -0.57 |
| Never more notes than a songbird-free moment of the same person | 2% | 22% | 55% | 90% | 100% | -0.46 |

A looser swap, where the songbird-free moment may have more notes, gives -0.27
(-0.35 to -0.18). The lowest change the data allow after correction is -0.065,
which is 11 to 24% of a full hush. So this could have seen a common hush and
could not have seen an occasional one. For question 2 a hush after 30% of the
alarm-like bouts would have been found 47 to 62% of the time, and after half of
them 87 to 96%.

**Was the right measure chosen?** Unclear. The rule was full-hush change divided
by spread. With -0.93 notes score 3.1 and the songbird score 1.4. With a
realistic hush notes score 0.9 to 1.9, so either could have won. The songbird
score gives +0.115 (-0.017 to +0.246) for question 1: no hush there either.

**Question 2 with the songbird score** (exploratory, seen after the fact)

| American Crow | Change | 95% interval | p |
|---|---:|---:|---:|
| Alarm-like less other bouts, same covariates | -0.184 | -0.368 to +0.019 | 0.08 |
| Per standard deviation of the alarm score | -0.080 | -0.177 to +0.022 | 0.12 |
| Most less least alarm-like third | -0.128 | -0.351 to +0.120 | 0.32 |
| Call-free moments of the same recordings | -0.020 | -0.292 to +0.258 | 0.94 |
| Other crows and ravens (24 alarm-like bouts) | -0.132 | -0.625 to +0.387 | 0.62 |

The extremes do not show more than the simple split, and notes show nothing. It
is a lead for a fresh sample at most.

**Does the alarm label hold on real bouts?** Yes. 55 bouts from 47 people overlap
a hand-labelled segment. With each person left out of training the score gives
AUC 0.92, catches 92% of the alarm-like ones and wrongly flags 26% of the
others. That last figure is above the 12% in the README's segment test, and it
would shrink a true difference. 77 of the 494 kept bouts come from recordings
that helped train the label. That cannot move songbirds.

## Verdict

Weakened. The arithmetic, order of work, duplicates, placebo and events hold.
The claims about what the test excludes, and the closing advice, did not.
