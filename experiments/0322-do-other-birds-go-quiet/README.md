# 0322 · Do other birds go quiet after crows call?

**No hush was found.** Songbirds gave 1.05 notes a second in the six seconds
before American Crows called and 1.09 in the six seconds after (4% more, 95%
interval 5% fewer to 13% more). Against call-free moments in the same
recordings the change was +0.04 on a scale from −1 (silent) to +1 (−0.04 to
+0.13, p = 0.33, 183 people). **Whether alarm-like calls do more is open**:
+0.02 (−0.11 to +0.14) in notes, −0.18 (−0.37 to +0.02) in BirdNET's songbird
score.

By the rule written beforehand question 1 is *underpowered*, not a null: the
interval had to stay inside ±0.12 and its upper end is +0.13. The open side is
more singing. On the side we asked about, a full hush after more than about one
bout in four to nine is excluded. A rarer hush would have been missed.

**[An audit](AUDIT.md) changed this headline.** The main number was reproduced.
But a third to a half of the counted notes are clicks and other sounds that
would carry on through a hush, so the first version ("one bout in fourteen")
claimed about twice the sharpness the test has. It also left out the songbird
score for the alarm question and said alarm-like calls "did no more".

2026-12-17 · CPU · [Plan](PLAN.md) · [Results](results.json) ·
[Known answers](settings.json) · [Later looks](exploratory.json)

## What was done

A bout is a short run of caws with no crow heard for six seconds on either
side. Every caw was found and judged on its own, so the bout's edges are known
to a fraction of a second. Songbirds were counted only in the six
seconds before and after, where no crow was heard, starting 0.3 s from the
bout. Call-free moments of the same shape came from the same recordings. A
moment counted only if BirdNET named a songbird expected at that place on at
least one side.

The measure is notes per second between 2.5 and 10 kHz, as
D = (after − before) / (after + before), averaged within a person and then over
people. It was chosen on 19 other crow and raven species, from known answers
only, and committed before any real bout was scored.

## Results

| Change in songbird notes, bouts less call-free moments | People | D | 95% interval | p |
|---|---:|---:|---:|---:|
| **American Crow (primary)** | 183 | **+0.042** | −0.043 to +0.128 | 0.33 |
| Less what the detector does by itself | 183 | +0.022 | −0.065 to +0.110 | |
| Only people with both kinds of moment | 93 | +0.045 | −0.061 to +0.155 | 0.41 |
| Nineteen other crows and ravens | 96 | +0.043 | −0.071 to +0.150 | 0.45 |

| Alarm-like bouts less other bouts, American Crow | People | D | 95% interval | p |
|---|---:|---:|---:|---:|
| **Same loudness, crowd, length and caw count** | 183 | **+0.017** | −0.105 to +0.142 | 0.80 |
| Call-free moments of the same recordings | 82 | +0.007 | −0.147 to +0.160 | 0.90 |
| BirdNET's songbird score in place of notes (added by the audit) | 190 | −0.184 | −0.368 to +0.019 | 0.08 |
| Per standard deviation of the alarm score | 183 | +0.013 | −0.052 to +0.076 | 0.69 |
| Per standard deviation of loudness | 183 | −0.011 | −0.079 to +0.056 | 0.76 |

494 bouts and 326 call-free moments were kept. 268 bouts were alarm-like and
226 were not. Holm over the two questions gives p = 0.66 and 0.80.

## Would we have seen it?

| Known answer | D |
|---|---:|
| Every sound above the background removed after the gap | −0.93 |
| The same in half of the seconds | −0.18 |
| Only the songbirds silenced, other sounds left (audit) | −0.27 to −0.57 |
| Real crow bouts added where no bird could react (153 mixtures) | +0.020 (−0.001 to +0.040) |
| The same, with a recorder that turns itself down after loud calls | +0.034 (+0.005 to +0.065) |

So the detector does not create a hush. If anything it hides a small one, and
the second row of the first table takes that out. With only the songbirds
silenced, a complete hush after 10% of bouts is found 22 to 28% of the time,
after 20%, 55 to 68%, and after 30%, 90 to 96%. (The first version gave 67% for
10%, which assumed every other sound stopped too.)

The alarm-like score was trained on hand-labelled segments, mobbing and
scolding against everything else, using caws cut out and placed in silence so
that the songbirds could not leak into it. On unseen recordists with one crow
calling it scores AUC 0.93, and 0.91 against alert calls alone, on the 1,282 of
2,495 segments where a caw is recognised by itself. On 55 bouts with a
hand label, with that person left out of training, it scores 0.92. The calls
were told apart. A hush after 30% of the alarm-like bouts would have been found
only about half of the time.

## Other checks, American Crow

| Check | D or difference | 95% interval |
|---|---:|---:|
| BirdNET's songbird score in place of notes | +0.117 | −0.015 to +0.251 |
| Three seconds each side | +0.051 | −0.062 to +0.164 |
| Nine seconds each side | +0.050 | −0.050 to +0.149 |
| Stricter "no crow" (0.03) | +0.016 | −0.070 to +0.100 |
| Songbird named at 0.5 or more | +0.108 | +0.006 to +0.213 |
| Change already under way before the bout | −0.004 | −0.158 to +0.153 |
| Background level | −0.07 dB | −0.33 to +0.19 dB |
| Corvus score left in the quiet windows | +0.002 | −0.000 to +0.004 |

The 0.5 row leans towards *more* singing after crows. It is one of ten
checks, uncorrected, and about half of it comes from call-free moments falling
rather than from bouts rising. It is not a finding.

With call-free moments in both roles, p fell below 0.05 in 6.8% of trials, a
little too often. That would favour a false positive, and there was none.

## Limits

* Six seconds, or nine at most. A slower change was not tested.
* The crow was there before it called, and these songbirds may be used to it.
  This says nothing about a crow arriving.
* Any sound above 2.5 kHz counts as a note, and about a third or more of them
  are not birds. If birds swapped song for alarm
  notes at the same rate, the count would not move.
* A hawk or a person can set off crows and silence small birds together. That
  would have looked like a hush, and no hush appeared.
* "Alarm-like" means it sounds like calls a person labelled mobbing or
  scolding. Nobody saw what these crows were calling at.
* Only bouts with quiet on both sides were used. Long mobbing scenes, the most
  likely place for a reaction, are left out.

## Departures from the plan

Before any real bout was scored: crow levels in the mixtures were raised to
match real bouts, the six measured windows also had to be free of crows, and a
bug that threw out bouts whose first caw shifted by a few milliseconds was
fixed.

After question 1 had been seen: question 2 first came out as "not a number",
because 32 bouts have a named songbird and no note on either side. They are
now dropped, as question 1 already did. Nothing else changed. The notes per
second, the simulation and everything in `exploratory.json` were added
afterwards.

## What changed

No build decision. Songbirds going quiet is not a common or strong enough
signal here to use as a label-free judge of what a crow call means, and nothing
should be built on it as it stands. An occasional hush, and a difference after
alarm-like calls, are still possible. Counting notes is too blunt to settle it: a
repeat should count only sounds BirdNET names as songbirds. The alarm
comparison would need about 400 people with usable bouts to find a difference
of 0.12, and this scan of 5,161 recordings gave 183. The sharper test is
playback: the same alarm and ordinary calls from a speaker, with no crow and
no hawk present, and several minutes of listening afterwards. The bout finder,
the crow-free windows and the caw-in-silence alarm score (AUC 0.93) can be
reused as they are.
