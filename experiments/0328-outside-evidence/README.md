# 0328 · When a known bird calls, does the sound of the call decide whether another bird answers?

**Not in any way this test could find. Rooks do answer each other, fast, but
the sound of the call did not tell which calls would be answered.** On 14 birds
kept out of every choice, an answered call outscored an unanswered one by the
same bird in the same recording 50.2% of the time (95% interval 44.7 to 54.5%,
p = 0.46, 221 answers). Chance is 50%, and the bar was 56%. The second before
the call, with no bird in it, scored 52.8%.

The answers themselves are clear. After a bird broke at least five quiet
seconds, another bird called within two seconds 21% of the time, against 7% in
equally long quiet gaps. About six in seven of the extra answers come in the first half
second, at seven times the usual rate.

These are captive rooks, close relatives of crows, not crows. What is new for
this project is that a person watched the birds and wrote down who called.

[Plan](PLAN.md), committed before any call was linked to what followed ·
[Results](results.json) · [Rehearsal](rehearsal.json) · [Choice on
development birds](chosen.json) · [Later looks](exploratory.json) · [Second
routes](audit.json)

## What was compared

A public dataset gives 28.5 hours of two colonies, 22 named birds, with every
vocalisation timed. We took 1,638 calls that broke at least five seconds of
quiet. 379 were answered by another named bird or by several at once. The
authors published on repertoires, not on who answers whom.

Each answered call was compared only with calls by the same bird in the same
recording that had gone at least as long with no answer and no further call.
That holds the caller, microphone, place, day and weather fixed. Loudness,
background level, recent activity and the observer's note of what the caller
was doing were removed by regression. Each held-out bird was scored by a rule
trained only on other birds.

| Held-out birds, score where 50% is chance | Score | 95% interval | p | Answers |
|---|---:|---:|---:|---:|
| **Sound of the call (primary)** | **50.2%** | **44.7 to 54.5%** | **0.46** | **221** |
| Second before the call, same recipe | 52.8% | | | 221 |
| Colony A birds only | 51.3% | | | 123 |
| Colony B birds only | 48.8% | | | 98 |
| Answers from named birds only | 50.2% | 42.2 to 55.5% | 0.47 | 126 |
| Any other bird within 5 s, even if the caller called again | 50.4% | 45.8 to 55.5% | 0.43 | 357 |
| Without calls near a noted disturbance | 49.6% | 44.7 to 53.7% | 0.57 | 207 |
| Rule from colony A, scored on colony B | 51.5% | 44.1 to 59.6% | 0.36 | 98 |
| Both halves, 21 birds with answers, each scored by the others | 52.8% | 47.9 to 56.2% | 0.05 | 350 |
| Loudness alone | 51.0% | 43.4 to 57.0% | 0.35 | 221 |
| **What was going on before the call, no sound** | **61.0%** | **52.3 to 67.7%** | **0.0005** | **221** |

All four parts of the bar failed. The row for both halves includes the
development birds, whose 59.8% was the best of nine recipes and did not hold
up.

The last row was a planned comparison. It comes from how busy the aviary was:
calls were answered more when other birds had called recently. That may be one
bird prompting the next, or everyone reacting to the same thing.

## Could the test have seen an effect?

- **The clips carry the caller's voice.** The same measurements named the
  caller among 12 birds in recordings they had not met 69% of the time, where
  guessing gives 8%. The second before the call gave 9%. Some callers were
  first identified by voice, which helps this number.
- **Planted effects were found when fairly large.** We dealt the real answer
  times to calls chosen by one measured property and ran everything again, 200
  times for each size.

| True strength, as a score | 50% | 57% | 60% | 63% | 68% |
|---|---:|---:|---:|---:|---:|
| How often the full bar was met | 0.5% | 21% | 57% | 86% | 99% |

The plan guessed that 57 to 58% would be found four times in five. That was too
hopeful; it takes about 63%. A weak influence of sound remains possible.

## The four questions from labels alone

Each bird counts once. The p values are corrected for asking four questions.

| Question | Result | 95% interval | p | Birds |
|---|---:|---:|---:|---:|
| **S1. Are openings answered more than quiet gaps?** | **+15 points** | **+9 to +21** | **0.0006** | **22** |
| S2. Once answered, does the caller call again more? | +1 point | -6 to +7 | 0.85 | 16 |
| S3. Does the usual companion answer beyond its share? | +8 points | -2 to +18 | 0.31 | 12 |
| S4. Is the last gap of a sequence longer than the first? | 61% | 48 to 73% | 0.31 | 17 |

**S1** holds in both colonies (+15 and +14 points), without calls near a noted
disturbance (+15), and when answers by several birds at once are left out (+8,
+3 to +13). Half of the answers within two seconds began within 0.28 s of the
call's end and 0.66 s of its start. Calls that overlapped the first one were dropped, and there were
only 29, so most answers were not simultaneous outbursts. A shared trigger
could still set off one bird after another.

**S2.** The caller called again within five seconds 43% of the time after an
answer and 45% after the same wait without one. Counting "several birds at
once" as a possible return gives +11 points, but birds that had been silent
rise by 14 points after anyone's call, so nothing is left for the exchange
itself.

**S3** leans positive in colony A and negative in colony B, which has two
companions with enough answers. Not settled.

**S4** points the same way as the crow result without confirming it. The plan
also asked whether the same bird's next sequence opens faster than the last one
ended. Here it did 54% of the time (41 to 67%), not the 75% reported for crows
in [0162](../0162-tempo-reset/README.md), where the caller could change across
the break. The species and the rules for a sequence also differ.

## Looked at afterwards

These were not planned and each needs its own test.

- **The final gap.** The last gap was longer than the one before it 68% of the
  time (62 to 74%, 17 birds), and 62 to 71% under four other definitions of a
  sequence. Crows gave 68% on the same measure in
  [0141](../0141-caw-timing/README.md). Here one bird is known to have made
  every call, so a change of caller cannot explain it.
- **Each bird's own answered calls.** Male rooks are reported to share almost
  no call types, so a rule learned from other birds may miss a personal signal.
  Training on the same bird's other recordings scored 46.9% (42.9 to 50.9%).
  This version finds a planted 63% effect only half the time.
- **Single properties.** None of 24 stood out after correcting for the number
  tried. The nearest was brightness, 55%, corrected p = 0.06.

## Limits

- Two captive colonies of rooks. Nothing here was measured on a crow.
- One observer timed the calls, sometimes named callers by ear, and heard the
  answers. The shorthand for what birds were doing has no published key; the
  companions were read from it.
- One bird in colony B supplies 52 of the 221 held-out answers.
- Only calls after five quiet seconds were tested. 29 that overlapped another
  bird were dropped, because the second bird would be in the clip.
- An answer means a sound. Looking, moving and approaching were not recorded.
- No call was played back, so this shows what goes together, not what causes
  what.

## Departures from the plan

- The expected sensitivity was wrong, as above.
- "Last gap against the one before" and the size of the slowing were written
  into the code before scoring but not into the plan, so they are exploratory.
- Place names became letters after scoring. The scores did not change.
- A second use of the outside data, one wild tagged crow with sound and
  movement, was not attempted.

## To run again

`sounds.py`, `rehearse.py`, `choose.py`, `run.py`, `explore.py`, `audit.py`, in
that order, with the interpreter named at the top of each. `audit.py` recomputes
the main score with separate code, without removing loudness and activity:
50.0%.

## What changed

Stop looking for an "answer me" sound in single isolated calls, at least one
shared between birds. This agrees with the null results of
[0119](../0119-do-calls-predict-what-happens-next/README.md) and
[0320](../0320-do-listeners-react/README.md), now with the caller known. Count
a call by another bird within about half a second as a likely answer: that is
where the extra calls are, and it gives future crow recordings a countable
response. What had just been happening predicted answers where sound did not, so
any later test of call meaning should have to beat recent activity first. The
slowing at the end of a sequence is worth one planned test on birds known by
name.
