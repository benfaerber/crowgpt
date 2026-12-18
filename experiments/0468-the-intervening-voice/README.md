# 0468 · The voice between the nest calls

**The sounds support a second caller.** A model trained
on other dates agreed with the broader survey on all 14
callers **given the two names** in each passage. With all
the birds in the colony as candidates, the model agreed on
11 calls and missed two of four short calls attributed to
the female's partner.

[Two annotated recordings](../../data/experiments/0379-what-calls-reveal/index.html#between)
· [Plan](PLAN.md) · [Results](results.json) ·
[What was left out](../0467-hidden-speaker-changes/)

## Same recording, two questions

One study selected clear nest calls from female rooks.
The other marked many kinds of calls. 0467 found two
disjoint passages in which a different named individual
came between the selected marks. In both passages it was
the female's male partner. These are selected examples,
with the boundaries supplied by the second study. We knew
the marked identities. There is no independent test of
how often an apparent repeat in new data will turn out
to be two birds.

For each colony fit [0343](../0343-voice-check/) on its
other dates, excluding the whole date of the passage.
Require at least one second of isolation for enrollment.
There are 1,393 and 226 training calls, including 194
and 39 from the two females, but just **three** from the
first male and 51 from the second. Score all 15 or seven
possible names, then check the choice between the two
specified names. We verified all nine overlapping
excerpts against the 0343 samples, features and hashes.

## How well did the annotated names rank?

| Recording A | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| Caller | F | M | F | M | F |
| Duration, ms | 430 | 193 | 416 | 211 | 724 |
| Gap before, ms | | 491 | 247 | 499 | 139 |
| Rank among 15 | 1 | 2 | 1 | 2 | 1 |
| Among same sex | 1 | 2 | 1 | 2 | 1 |

| Recording B | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Caller | F | M | F | F | M | F | F | F | F |
| Duration, ms | 238 | 142 | 580 | 632 | 133 | 548 | 450 | 516 | 413 |
| Gap before, ms | | 12 | 41 | 305 | 84 | 0 | 426 | 313 | 181 |
| Rank among seven | 2 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Among same sex | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

The two males' calls are short. None was selected in the
nest study. In B two other female calls are also missing
from that selection. The fifth and sixth calls share a
boundary. Decay or other voices can contaminate an excerpt.

| Inputs | A, full / pair correct of 5 | B, full / pair correct of 9 |
|---|---:|---:|
| Voice, louder channel per call | 3 / 5 | 8 / 9 |
| Fixed microphone 1 | 4 / 5 | 7 / 9 |
| Fixed microphone 2 | 3 / 5 | 8 / 9 |
| Use all other training clips | 5 / 5 | 2 / 9 |
| Duration | 0 / 5 | 0 / 4 |
| Level and channel | 0 / 3 | 1 / 7 |

The second microphone maximized the weakest band-limited
level across the calls at both sites. The two microphone
checks change the test channel only. The wider training
set, including 83 and 222 calls by the males, got all four
male names right but missed **every** female call in B.
Duration alone picked the right partner at each position
in A when restricted to two names. It would be premature
to attribute the performance to caller-specific timbre.

Run `python run.py` with the 0343 features, the 0432 local
data and the 0467 results available.

**What changed.** Keep the complete audio around a sequence
even when the selected calls all come from one bird. Show
the second voice, and distinguish recognizing a change from
naming the bird that joined.
