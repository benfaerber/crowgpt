# Audit of 0328

**Verdict: weakened.** The main number is right: 50.2% on 14 held-out birds,
where chance is 50%. The plan came first and the labels are good. But the test
was less able to find a real effect than the README said. The null makes a
strong "answer me" sound shared between birds unlikely. It does not rule out a
moderate one. The README's headline, sensitivity paragraph, one table label
and last paragraph were corrected.

Code: `second_audit.py` (numbers in `second_audit.json`) and
`second_audit_sound.py` (`second_audit_sound.json`). Neither imports the
author's code. Everything here was done after the result was known, so nothing
below is a new finding.

## 1. Plan and order of work

- PLAN.md was committed at 23:02:37, the code and rehearsal at 23:15:58, the
  frozen recipe at 23:16:00 and the held-out score at 23:33:43.
- Since then the plan has changed only in place names and a footnote saying so.
  The scoring code has changed only in those names and one sorting fix.
- Every planned test is reported. Two rows in `results.json` were left out of
  the README and change nothing: only clear calls 48.1%, covariates left in
  49.8%.
- One table label was wrong. "What was going on before the call, no sound" also
  held the call's loudness, the background level and the observer's notes.

## 2. The main number, from separately written code

| | Author | Audit |
|---|---:|---:|
| Openings / answered / with a fair rival | 1,638 / 379 / 350 | 1,638 / 379 / 350 |
| Held-out score, 221 answers | 50.2% | 50.2% |
| 95% interval | 44.7 to 54.5% | 44.6 to 54.7% |
| p | 0.46 | 0.45 |
| Second before the call | 52.8% | 52.8% |

- It starts from the author's cached sound measurements. Cached call lengths
  match the labels to 0.01 ms; the measurements were not recomputed.
- Without the bird that supplies 52 of the 221 answers: 50.5%.
- Resampling 18 days instead of recordings: 45.1 to 54.4%.
- All nine recipes on the held-out birds: 47.9 to 52.1%. The null does not hang
  on the recipe that was chosen.

## 3. Ways it could be wrong

**Many "answers" are chance. This is the main problem.** An answer was any call
by another bird within 5 s. Equally long quiet gaps are also followed by calls.

| Delay | After a call | After quiet | Share beyond chance |
|---|---:|---:|---:|
| 0 to 0.5 s | 13.8% | 2.0% | 86% |
| 0.5 to 1 s | 3.5% | 1.7% | 52% |
| 1 to 2 s | 3.5% | 3.4% | 1% |
| 2 to 5 s | 3.1% | 8.2% | 0% |

About 57% of the answers are beyond chance, so about 43% need not have had
anything to do with the call. This is a rough figure. It ignores that the
caller often calls again first.

**Quick answers only.** The score was run again counting only answers within a
limit. Held-out birds: 52.1% at 0.5 s, 52.9% at 1 s (46.8 to 57.3%, p = 0.12),
51.6% at 2 s. All 21 birds at 1 s: 55.9% (49.7 to 60.2%, p = 0.002). That
includes the birds used to choose the recipe, its interval touches chance, and
it does not clearly beat the second before the call (52.9%). Unsettled.

**"Several at once" labels.** 132 of the 331 answers within 2 s carry this
label, which does not say who called. Counting named birds only, on both sides,
the excess over quiet gaps is +6.7 points (2.6 to 11.1, p = 0.004), not +15.1.
The README's +8 left these labels out after calls but not after quiet gaps.

**Shared trigger.** If one event set off both birds, the second call should
often start almost with the first. After a named first caller, no second call
began within 0.1 s of the first call's start, and starts peaked at 0.4 to
0.5 s. After longer calls the second bird started later (median 0.70 s against
0.50 s). That looks more like waiting for the call to end. But 79 outbursts
were labelled "several at once" from their first moment, and those could be
shared triggers. Not ruled out.

**Recent activity.** Loudness and background alone score 49.2%. Activity before
the call alone scores 59.3% (51.5 to 65.3%). The number of calls by others in
the last minute scores 59.2% for answers. The number of calls in the last
minute scores 58.9% (56.0 to 62.2%, 624 cases) for whether anyone calls after
five seconds of silence. So it mostly reflects how much the aviary is calling,
not how a call is received.

**Duplicates.** No two label rows in a file share both times, and no two files
of one session overlap in time. The audio itself was not compared for copies.

## 4. Could it have found a real effect?

Answers were dealt to calls by one measured property and the frozen recipe was
run 100 times for each row, with the planned bar.

| What depends on the sound | True score on those answers | Bar met |
|---|---:|---:|
| Every answer, as in the README | 60% | 63% |
| Every answer | 63% | 83% |
| Only answers beyond chance | 63% | 37% |
| Only answers beyond chance | 68% | 66% |
| Only answers beyond chance | 72% | 92% |
| Every answer, direction differs by bird | 68% | 7% |

The first two rows agree with the author's rehearsal. The fair reading is that
sound would have to pick out real answers about 70% of the time to be found
four times in five.

**Real differences, not planted ones.** The same method was asked to rank
labelled differences inside one bird and recording. Begging calls: 61% (45 to
74%, 28 calls, 7 birds). Nest calls: 44% (37 to 69%, 152 calls). Caller calls
again: 49% (45 to 52%, 743 calls). Flight had only 12 usable calls. So the
method has not been shown to find any real situation across birds here. Naming
the caller (69%) shows that the clips carry voice, which is a different thing.

## 5. Raw sound

- 24 openings were drawn as spectrograms, 12 answered and 12 not. 22 show a
  clear call where the label says. Two, both by Feisty, are very faint. Ten of
  the 12 answers are clear. One by Brain is lost in other noise, and one by
  Bashir cannot be seen on the microphone drawn. No rook call was visible after
  the 12 unanswered ones.
- 163 of the 1,638 openings stand less than 6 dB above the background.
- In 250 unanswered openings the next 5 s hold a sound 12 dB above background
  21.6% of the time, against 15.6% in the 5 s before. So about 6 in 100 may
  hide an unlabelled answer. For 250 answered ones it is 96.8%.
- The second before a call is not always empty. Small birds and knocks are
  common, so "no bird in it" became "no rook labelled in it".
- The caller does seem to change. Level across the microphones shifts by a
  median 1.7 dB from the call to a named bird's answer, and by 0.6 dB when the
  same bird calls again (114 and 475 pairs).

## 6. The final gap

The exploratory number reproduces. The last gap is longer than the one before
it 68% of the time, against 56% for earlier steps in the same sequences, a
difference of 12 points (5 to 18, 17 birds, 366 sequences). So the end slows by
more than a steady drift would give. It is still unplanned.

## Left for someone to decide

The colonies' place names are still in the first three commits of this folder
and in the lines removed by the fourth. I did not rewrite history. Decide
before any push.
