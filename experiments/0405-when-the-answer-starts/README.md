# 0405 · Longer calls and the time of the reply

Including early answers, the longer of two replayed calls was
the answered one **54.47%** of the time across seven original
recordings. Using the end of a sound to forecast when a reply
would arrive gave **−0.002 bits per reply** relative to using
the start. The ordering passed the follow-up criterion, the timing
prediction did not.

[Plan](PLAN.md) · [Results](results.json) · [Earlier comparison](../0403-which-call-draws-a-reply/)

## Bring back the early answers

The earlier analysis required no new start for the first 250 ms.
A short call may leave room for an early answer. Excluding these
could favor longer calls among the remainder. Keep that guard on
the original recording to protect measurement, and for repeat
playbacks. Now allow the listener to start at any positive delay.
Require the recording to continue for at least 1.2 s.

In the 13 natural-sequence replays with nine new listeners, there
were 15,994 eligible playbacks and 1,987 first replies 100–800 ms
after onset. Of these, 8,973 playbacks with 1,908 replies were in
ten-minute blocks with at least one reply and one miss. Compare
all answered sounds with all misses in the same block. Use the
0403 block weights, then average replays within source and sources
equally. The number in comparison varies because different windows
change which blocks contain both outcomes.

| Window for first listener start | In comparison | Longer wins | Sources above half |
|---|---:|---:|---:|
| 100–800 ms after start | 8,973 | 54.47% | 7/7 |
| 100–1,200 ms | 9,487 | 53.78% | 7/7 |
| 100 to under 250 ms | 5,597 | 53.51% | 4/7 |
| 250–800 ms | 8,320 | 53.34% | 7/7 |
| 250–800 ms, earlier starts excluded | 7,697 | 53.98% | 7/7 |
| 50–600 ms after end | 8,689 | 53.61% | 7/7 |
| 100–800 ms, no further playback start through 800 ms | 7,835 | 54.04% | 7/7 |

The primary one-sided sign-flip p is .0078 by original recording.
The same ordering gives 54.74% by listener (8/9 positive), 54.69%
keeping one replay per distinct original and distinct new listener
(6/7), and 53.77% across 14 live subjects in the 30 fixed and
random-interval sessions (11/14). Some birds appear in both
conditions or several roles. The endpoint was set after seeing
0403 and after the earlier study reported selective responses.

## Which clock?

Predict a distribution over 10 ms ticks given that the recipient
answers in a specified time window. Normalize over exactly those
ticks for each call duration. Fit the density using fixed and
random-interval playback, excluding as live subjects both original
birds and the new listener. With a 50 ms gap after the sound and
an 800 ms upper bound after onset, 1,829 replay answers contribute.

| Origin of the reply clock | Bits per reply relative to start |
|---|---:|
| Quarter of the way through the sound | −.0015 |
| Midpoint | −.0016 |
| Three quarters | +.0037 |
| End | −.0020 |

The end wins for two sources of seven (p = .656). A 250 ms lower
bound after onset gives +.0145 bits but only five positives
(p = .172). A 100 ms end guard gives +.0029. Without later playback
starts through 800 ms the gain is −.0025. Re-measuring duration
in the replay gives +.0012. Leaving each recipient out in turn
within fixed and random playback gives −.0048. Simulations with
the same selection recover the correct clock for known starts and
ends, with under .001 bits difference for uniform reply times.

Run `run.py` after 0401 in the 0396 Python environment. The
[tests](test_answer_time.py) check coverage, early answers,
normalization, the numerical gradient and simulated recovery.

**What changed.** The association with duration survives restoring
early replies. The timing results give no convincing preference for
the end of a sound. Length, loudness, call type and detection
quality may covary. A 54.47% rank score is neither an answer rate
nor the effect of experimentally lengthening a call.
