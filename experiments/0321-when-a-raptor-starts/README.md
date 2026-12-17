# 0321 · Does crow calling change when a raptor is first heard?

**Not that we can detect, and the sample is too small to rule out a modest
change.** Crows called 31% less in the seconds after the first hawk, falcon,
eagle or owl was heard, and 32% less after the first ordinary songbird. On
the planned log scale the difference is 3% fewer calls, with a 95% interval
from 33% fewer to 39% more (p = 0.85, 41 events, 36 people). The planned bar
is not passed.

The shared fall needs no reaction to either bird. We only kept recordings
where crows were calling beforehand, so calling drops after any moment: by
18% after random times with no new bird. A new bird is also easiest to
detect in a lull: birds mixed in from the first second, which the crows never
heard, were followed by about 37% fewer calls when BirdNET first caught them
late. Without the songbird comparison this would have looked like crows going
quiet for hawks.

*Changed by the [audit](AUDIT.md), 2026-12-17. The conclusion stands. This
section used to say 45% and 43% less, which are averages of log ratios and
not of calling, and called the cause of the fall only likely. The sizes this
sample could detect were also corrected, under Limits and What changed.*

## What was done

BirdNET scanned 9,676 recordings (220 hours) and kept a timeline of every
species. In 432 of them a raptor reached 0.5 confidence. After requiring at
least 9 seconds on each side, crows calling before, a species expected at
that place, and no cuts or reposts, 114 were left. Each one was looked at
as a spectrogram before any caw around it was counted. 62 were clearly
raptors, 26 unsure, 26 wrong or already calling earlier. Jays copy hawks, so 15 hawk
events with a jay nearby were set aside. That left 47 events, and 41 could
be measured: five had too few caws before, one was mostly covered. 17 of
the 41 are Red-shouldered Hawks.

Each raptor event was compared with three songbird events from other
people's recordings, matched on how much the crows were calling, how loud
they were, how many there seemed to be, the time of the onset and how sure
BirdNET was. [Plan](PLAN.md) · [Results](results.json) ·
[Review answers](review.json)

## Results

| Measure, raptor compared with songbird | People | Difference | 95% interval | p |
|---|---:|---:|---:|---:|
| **Calling rate (primary)** | 36 | −3% | −33% to +39% | 0.85 |
| Primary, less the artefact below | 36 | +1% | −38% to +65% | |
| Caw length | 27 | −1% | −11% to +11% | 1.0 |
| Time between caws | 24 | −4% | −15% to +8% | 1.0 |
| Pitch of the strongest band | 27 | −3% | −9% to +2% | 1.0 |
| Harshness | 27 | +9% | −10% to +30% | 1.0 |
| Loudness | 27 | −0.6 dB | −2.1 to +0.9 dB | 1.0 |
| Crowd score, 0 to 1 | 34 | +0.02 | −0.05 to +0.10 | 1.0 |

The p values below the primary are adjusted for six tests. People are the
unit throughout.

| Check | People | Calling rate difference | p |
|---|---:|---:|---:|
| American Crow only | 24 | −17% (−50% to +29%) | 0.37 |
| Other crows, ravens and rooks | 12 | +20% (−32% to +101%) | 0.46 |
| Onset confidence 0.7 or more | 35 | +3% (−31% to +45%) | 0.89 |
| Unsure raptors added | 52 | +1% (−28% to +37%) | 0.97 |
| Jay recordings added | 45 | −11% (−39% to +27%) | 0.43 |

Background noise did not shift more at raptor onsets (+0.5 dB, −0.3 to
+1.3). With songbird events put in the raptor role, the test gave p below
0.05 in 4.5% of 200 trials, as it should.

## A hawk hides crows from the counter

Real raptor calls were added to recordings whose crows never heard them.

* A plain count of caws fell by 38% in these mixtures. Songbirds cost 12%.
* Counting caws only in the time the new bird leaves uncovered brought both
  to within 3%, so that counter was chosen, before any raptor event was
  measured. In the other half of people its masking error was again within
  3% for both. It finds 96% of hand-marked Carrion Crow calls.
* BirdNET's own share of crow windows fell more at real raptor onsets than
  at songbird onsets (−0.11, p = 0.026). The mixtures show nearly the same
  gap with no reaction possible (−0.22 against −0.14), so masking can
  explain most of it.

## Limits

* This sample could find twice as many or 45% fewer calls four times in five
  (corrected by the audit from 70% more or 40% fewer). Finding a quarter
  fewer would take about 160 people, and a quarter more about 310. This scan
  gave 36.
* The counter misses caws much quieter than the ones before the onset. Two
  events scored as crows falling silent were not. Counting again with lower
  thresholds gives +6% (−20% to +40%), still no difference.
* In two or three events the raptor was already calling faintly before the
  marked onset. Leaving them out changes nothing.
* The crows may have seen the raptor long before it called, and some
  raptors call because crows are already chasing them. A null at the first
  sound is not a null at the first sight.
* Calls the crows gave during the raptor's own calls are left out.
* Only 3 events were owls. Nothing can be said about them.
* One reviewer judged the spectrograms, by eye, and the crows' calls were
  visible on the panels. Nobody listened to them.
* The raptor sounds in the mixtures came from 16 recordings, 12 of them of
  Red-shouldered Hawks.

## Departures from the plan

These were written into the plan and committed before any raptor event was
measured: the counter and how it was chosen, three matches in place of
five, an earlier-detection limit of 0.2 in place of 0.1 with those windows
checked by eye, dropping spliced files and reposts, and reading only the
first 300 s of other Corvus files.

Not written there: songbird events that looked doubtful on the panels were
kept (7 of 115 viewed), and most songbird events were not viewed at all.

[extra.py](extra.py) and
[exploratory.json](exploratory.json) came afterwards and are exploratory.
They show no difference under any of the twelve counters, with or without a
raptor in the recordist's notes, or by how busy the crows were beforehand.

## Reproduce

`scan.py`, `events.py`, `review.py <batch>`, `answers.py`, `check.py`,
`overlay.py sounds`, `overlay.py mix 0`, `run.py measure placebo`,
`run.py settings`, `overlay.py mix 1`, `run.py measure raptor`,
`run.py test`, `extra.py`, with the BirdNET Python. The timelines are in
`data/experiments/0321-when-a-raptor-starts/timelines/`, described in
`FORMAT.md` there.

## What changed

Stop looking for raptor reactions at the first raptor sound in this archive:
it holds between an eighth and a quarter of the people needed. Any study that asks what crows
do after another sound starts now needs two controls, an ordinary sound
aligned the same way and the sound mixed into recordings where the crows
could not have heard it. A random moment in the same kind of recording is a
third, and cheap. Without them this data shows calling fall by a third, and a
plain count adds another fall that is not real. The question itself needs a
camera or a known release time, so that the moment the crows see the bird
is recorded. The timelines of 9,676 recordings are ready for other
experiments.
