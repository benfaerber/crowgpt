# 0495 · The first decision about a new voice

**In 23 of 31 first encounters the finch acted according
to the old category rule, thereby making an error.**
The original study established persistence of this rule
on newly added items. This test takes it down to a single
decision per newly encountered voice per listener, using
the [earlier logs](../0494-did-they-hear-it-before/) too.

[Plan](PLAN.md) · [Results](results.json)

Use all seven listeners. Select the **first recorded
reversal date** for each. Drop every speaker code starting
with unknown, every code on any previous day regardless
of type, and every occurrence after the first. Verify
that each eligible voice has the opposite assignment
to the original rule on that first trial. Six decisions
were made up to and including the first wait on an added
item for the respective listener, with four following
the old rule. The others could have been informed by
responses to other added items.

| Listener | Original type pair | Wait on trained positive | Interrupt on trained negative | Balanced |
|---|---|---:|---:|---:|
| 1 | DC and Te | 1/1 | 3/3 | 100% |
| 2 | Th and Te | 3/3 | 1/2 | 75% |
| 3 | DC and Te | 2/3 | 0/1 | 33% |
| 4 | DC and Te | 1/3 | 1/1 | 67% |
| 5 | DC and Te | 1/1 | 2/3 | 83% |
| 6 | Th and Te | 1/1 | 3/4 | 88% |
| 7 | Th and Te | 2/3 | 2/2 | 83% |

Give the two directions equal weight per listener and
listeners equal weight. The mean **75.6%** just clears
the 75% target, with six of seven above half. DC vs Te
alone gave 70.8%, Th vs Te 81.9%. Flipping each listener's
mapping as a whole gave as high a score **3/128** times.
Redistributing each listener's waits over its eligible
positions gave 2,880/192,000 (.015). These are one-sided
exchangeability checks. The task did not independently
randomize the rules across birds or calls. Vocalizers,
stimuli, boxes and contingencies recur.

## Choices that change the result

| First logged reversal | Old rule | Balanced | Listeners above half |
|---|---:|---:|---:|
| First voice, primary | 23/31 | 75.6% | 6/7 |
| Drop voices appearing in both types that day | 18/25 | 72.6% | 5/7 |
| Omit 1 or use selected reversal dates | 19/27 | 71.5% | 5/6 |
| Omit 5 with some early speaker labels missing | 20/27 | 74.3% | 5/6 |
| First per new voice × type, known names | 40/52 | 76.8% | 7/7 |
| First per new file, including unknowns | 366/560 | 65.4% | 7/7 |
| All added, including repeats | 1,889/3,920 | 60.1% | 7/7 |
| All added on study dates | 1,996/4,020 | 62.2% | 7/7 |

The selected day leaves no unseen added voices for
listener 1. For listener 8 without the control phase,
four of five choices followed the rule but the score
was 50% after weighting the two directions. For the
very first added trial there was agreement in five of
seven listeners. Six of those trials were trained positives.

On the earlier expansion with the unchanged rule, there
were 20/33 correct first-voice decisions. One listener
lacked a type after exclusions. The six balanced scores
averaged 63.2%, four above half. Taking the first of each
new filename gave 430/551, 78.4% balanced and all seven
above half. Stimuli and ordering differ between phases.

Run `python run.py` with 0494 available. The logs cannot
verify every sound heard in a bird's life, the waveform
content of a file or whether a wait reflects deliberate
recognition. Dated starts include sessions that may have
had technical problems.

**What changed.** The old-rule preference is still visible
at first voice occurrences. Its size is sensitive to a
handful of voices. Avoid calling later first encounters
feedback-free.
