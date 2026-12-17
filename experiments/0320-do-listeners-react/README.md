# 0320 · Do the other crows in view react when a crow calls?

**No reaction was found, but this test could not have seen an ordinary one.**
After a crow broke at least three quiet seconds, the crows that had not called
moved 10% more than usual over the next 0.8 s, with a 95% interval from 7% less
to 30% more (51 held-out people, 87 calls, p = .26). By the rule written
beforehand that is a null. If every listener had turned its head once, the
measure would have risen by about 8%, and the test would have noticed one time
in seven. What it does rule out is most listeners shifting their whole body.

*The [audit](AUDIT.md) reproduced the number and changed this headline.* It used
to say the instrument was shown to work because crows alone in view moved 12%
more at their own calls (p = .013). The background beside those crows moved
about 8% more too, and on held-out people the crows did not move beyond it
(+0.002, −0.115 to +0.119). Callers are only seen clearly with everyone
together, within 0.3 s of the sound (+0.133, +0.029 to +0.239).

The kind of call made no measurable difference, and birds did not stand taller
after a call.

[Plan](PLAN.md), committed before any movement at a call was measured ·
[Numbers](results.json) · [Rehearsal](rehearsal.json) · [Later looks](explore.json)

## What was measured

We listened again to all 3,138 indexed clips that ever hold two tracked birds.
271 isolated calls came with two or more corvids already in view. After
dropping sounds that were not clearly a corvid on their own, reposts, and shots
where the background or the bird could not be held still, 155 calls from 84
people remained. A quarter of people by hash, plus those whose footage had been
looked at early, chose the window. The other 51 people were scored once.

Movement is the grey-level change inside a fixed rectangle where each bird
stood, with the background pinned, as a log ratio of after to before. It is
compared with 1,075 quiet moments from the same set of clips.

We cannot tell which bird called. One caller can account for at most 1/N of the
average over N birds, so its share is subtracted, using how much lone crows move
at their own calls. Log units below: +0.10 is 10.5% more movement.

| Held-out people | Change | 95% interval | p | People |
|---|---:|---:|---:|---:|
| **Listeners, caller's share removed (primary)** | **+0.094** | **−0.072 to +0.260** | **.26** | **51** |
| All birds in view, caller included | +0.101 | +0.002 to +0.199 | .046 | 51 |
| Lone crows at their own calls | +0.113 | +0.023 to +0.204 | .013 | 76 |
| Background patches beside those lone crows (audit) | +0.078 | −0.000 to +0.158 | .05 | 63 |
| Lone crows beyond those patches (audit) | +0.002 | −0.115 to +0.119 | .98 | 63 |
| Listeners, the same test ending 0.4 s *before* the call (audit) | +0.171 | −0.014 to +0.360 | .07 | 51 |
| Listeners, if callers in company move twice as much | +0.028 | −0.162 to +0.216 | .76 | 51 |
| Background patches beside the birds | +0.036 | −0.037 to +0.119 | .36 | 48 |
| Listeners beyond those patches | +0.162 | −0.025 to +0.357 | .09 | 48 |
| Dropping the most responsive bird, against all birds at quiet moments | −0.133 | −0.229 to −0.044 | — | 51 |

The bar needed an interval clear of zero, at least +0.10, and a result that
stood beyond the background patches. All three failed. The second row is clear
of zero and is not evidence about listeners: one caller moving 31% more would
produce all of it. The last row leans negative by construction. In rehearsal it
came out positive only about a third of the time even for a 35% reaction.

| Secondary, held-out | Difference | 95% interval | p |
|---|---:|---:|---:|
| Alarm-like calls less other calls (30 and 27 people) | +0.028 | −0.153 to +0.196 | .74 |
| Birds standing taller, calls less quiet moments | −0.013 | −0.072 to +0.046 | .67 |
| Loud calls less faint calls (not part of the correction) | +0.125 | −0.043 to +0.300 | .14 |

## Timing

Held-out movement against quiet moments, by time from the start of the sound:

| Seconds | −0.5 | −0.3 | −0.1 | +0.1 | +0.3 | +0.5 | +0.7 | +0.9 | +1.1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Birds in company | −.02 | +.01 | +.18 | +.14 | +.03 | +.05 | +.12 | +.05 | +.10 |
| Lone callers | +.03 | +.17 | +.17 | +.12 | +.15 | +.17 | +.17 | +.12 | +.03 |
| Background patches | +.04 | +.06 | +.00 | +.06 | +.09 | +.04 | .00 | −.05 | .00 |

Each column covers 0.2 s from the time shown. In company the largest value sits
on the sound itself, where a caller would be moving and a listener has had no
time to answer. Sound and picture are lined up well enough to see that.

## Checks on the instruments

- **The obvious test is wrong.** The first idea was to follow the second most
  responsive bird, since at most one can be the caller. Compared with the second
  most responsive bird at quiet moments, that test reported listeners in 32–42%
  of rehearsals where only the caller moved.
- **Sensitivity.** Rehearsed on quiet moments, a 22% change was found 67–75% of
  the time. The real data were noisier than the rehearsal (standard error .085
  against .067), so the true sensitivity is lower. The audit puts it at 48–64%,
  and shows that a 22% change is more than a head turn and back by every listener.
- **Call times.** Real calls laid into other clips 15 dB or more above the
  background came back with a median error of 0 ms. An earlier call 10 dB
  fainter went unnoticed in 7–28% of those, so some "first" calls were not.
- **The birds.** 33 of 35 sampled events showed two corvids in separate boxes.
  One showed a crow and a pigeon, one a crow and a small cypress. Six of 91
  boxes held no corvid. Sampled calls were all corvid calls, 20 of 20. One
  reviewer, an AI, did this.
- **Staged films** with a shaking camera and one bobbing bird: only the bird that
  bobbed responded (`test_0320.py`).

## Looked at afterwards

Exploratory, on all 84 people with the development half included.

| | Listeners | 95% interval |
|---|---:|---:|
| Everyone | +0.115 | −0.030 to +0.253 |
| Everyone, beyond the background patches | +0.200 | +0.021 to +0.377 |
| Three or more birds in view | +0.137 | −0.015 to +0.284 |
| Exactly two birds | +0.039 | −0.192 to +0.257 |
| American Crow calls only (48 people) | +0.190 | +0.050 to +0.341 |
| Steadier camera | +0.109 | −0.081 to +0.301 |
| Surer calls | +0.117 | −0.055 to +0.280 |
| 0.5 to 1.5 s after the call | +0.073 | −0.081 to +0.231 |

Every estimate is positive and two of the eight are clear of zero. The window
was chosen on some of the same people and nothing here is corrected for the
number of looks. The American Crow row also borrows its caller's share from lone
crows of every species. A small reaction is possible.

The audit does not support carrying the American Crow row forward. Measured
against American Crows' own quiet moments and lone callers it is +0.146 (−0.023
to +0.316), and the same sum on a window that ends 0.4 s before the call gives
+0.237 (+0.043 to +0.428). Nobody can be answering a call that has not happened.

## Limits

- Most crows in these clips are feeding or being fed by whoever is filming, and
  already moving. A glance or a pause could be lost in that. Gaze, which is what
  a listener might change first, was not measured.
- The caller's share assumes crows move as much when calling in company as when
  alone in view. If they move more, the listeners' figure falls.
- "Alone in view" means one bird was measured. Only 96 of those 239 calls had no
  other box on screen, and 29 began with two or more counted birds (audit).
- Some callers were off screen. If that happens more in company, the subtraction
  is too large; if more when one bird is in view, it is too small.
- Public footage, species read by a model, about a dozen corvid species pooled. The
  alarm-like label comes from an American Crow model with known weaknesses.

## Departures from the plan

None in the scoring. Fewer held-out people survived the camera gates than
rehearsed (51 against 57–58). The plan quotes the rehearsal's first run; the
table in `rehearsal.json` is a second run after reposts were settled, and
differs in the second decimal.

## Running it again

`sounds.py`, `events.py`, `calls.py`, `twins.py`, `mixtures.py` and `posture.py`
run in `crowgpt/.venv`. `motion.py`, `rehearse.py`, `run.py` and `explore.py` run
in a small environment with numpy, scipy and opencv-python-headless at
`data/experiments/0320-do-listeners-react/venv`. Order: sounds, events, motion
quiet, calls, twins, posture quiet, rehearse, motion call, posture call,
`run.py choose`, `run.py score`. CPU only, about two hours.

## What changed

No model, threshold or shipped feature changed. The project still has no
measured response from a receiver, and this is not evidence that there is none:
a glance or a head turn would have been missed. Counting movement around calls
in more of the same footage is a poor way to look for one: with this much noise a 10% effect needs about 290 people, and the whole
corpus gave 84. Two things carry over. Any later test with an unknown caller
must subtract a lone caller's share instead of following the second bird. And a
movement test needs its background patches scored for the callers as well as the
listeners, and a window before the call scored as a placebo. Lone callers do
seem to move from about 0.3 s before their sound, so the pipeline can be pointed
at fixed-camera footage where the caller is known and heads are large enough to
see which way they turn, once it is shown there that a head turn registers.
