# Audit of 0320

**Verdict: weakened.** The planned number is real and I got it again with my own
code. It is a null by the rule written beforehand. But the README used it to say
"only a large reaction is ruled out, and the instrument is not blind", and the
second half does not hold up. The lone-caller check that was meant to prove the
instrument works fails its own background control on held-out people, and a head
turn by every listener would have gone unnoticed most of the time. The right
reading is that the question is still open. The README's headline was changed to
say so.

The code is in `audit/`. `checks.py` shares nothing with the experiment's scoring
code but starts from the same cached frames' measurements. `planted.py` uses the
experiment's `motion.py` on purpose, because that is what it tests.

## 1. Order of events

`PLAN.md` was committed at 21:38:43 (829e1887). In the cached measurements all
1,547 quiet moments come before all 700 calls, and an earlier first pass holds
quiet moments only. The choice of window was committed at 21:45:46 (687eb096)
and `results.json` was written at 21:45:49. The primary test, the window and the
bar did not change, and the README lists its departures. I found nothing hidden.

## 2. The primary number

| | Author | Audit |
|---|---:|---:|
| Listeners, held-out (51 people, 87 calls) | +0.094 (−0.072 to +0.260), p .26 | **+0.094** (−0.075 to +0.267), p .27 |
| All birds in company, held-out | +0.101 (+0.002 to +0.199) | +0.101 (+0.002 to +0.203) |
| Lone callers, held-out (76 people) | +0.113 (+0.023 to +0.204) | +0.113 (+0.022 to +0.205) |
| Listeners beyond patches, held-out | +0.162 (−0.025 to +0.357) | +0.161 (−0.027 to +0.353) |
| Listeners, everyone (84 people) | +0.115 (−0.030 to +0.253) | +0.115 (−0.034 to +0.256) |

## 3. Was the instrument shown to work?

The plan's fifth condition is that lone callers are seen to move. It was scored
without the background control, and the README did not give that control for lone
callers. It matters:

| Lone callers, change at their own call | Held-out | Everyone |
|---|---:|---:|
| Bird, where a background patch could be placed | +0.079 (−0.022 to +0.181) | +0.132 (+0.038 to +0.228) |
| The patch itself | **+0.078** (−0.000 to +0.158) | **+0.092** (+0.019 to +0.167) |
| Bird beyond its patch | **+0.002** (−0.115 to +0.119) | +0.040 (−0.062 to +0.143) |
| Bird filling too much of the picture for a patch | +0.205 (+0.018 to +0.402) | +0.217 (+0.065 to +0.371) |
| Beyond its patch, only 0.3 s either side of the onset | +0.085 (−0.029 to +0.204) | **+0.133** (+0.029 to +0.239) |

So callers probably are seen, at the sound itself and in close-ups. They are not
seen beyond their background in the scored window on the scored people. The last
row is my own choice of window, made after looking, so it is exploratory.

This also explains the README's "listeners beyond the patches, +0.200". Lone
callers barely move beyond their patches, so almost nothing is subtracted for
the caller and the whole group's change is handed to the listeners.

**"Alone in view" mostly was not.** Of 239 lone calls, 96 had no other box on
screen, and 29 began with two or more counted birds and lost some at the gates.
In company, 53 of 155 calls lost a bird the same way, which makes the caller's
1/N too large. Correcting either one changes little: the held-out listeners come
to +0.069 (−0.105 to +0.249) with callers truly alone, and +0.088 (−0.070 to
+0.253) with the share taken over birds in view.

## 4. Could it have found a real reaction?

I painted known movements into real quiet footage of 54 people, in the largest
bird, and measured them with the experiment's own code. The chance of finding
each comes from the held-out standard error of 0.086, and assumes that **every**
listener does it.

| Every listener… | Rise | Chance of finding it |
|---|---:|---:|
| turns its head once (a fifth of its size) | +0.078 (8%) | **15%** |
| turns its head and turns back | +0.155 (17%) | **43%** |
| shifts its whole body by a sixth of its size | +0.417 (52%) | over 99% |

- The smallest change found 80% of the time is 0.241, or 27%.
- With quiet moments standing in for the real held-out calls (300 rounds), a 0.2
  change was found 48% of the time and false alarms came to 6.7%. From the real
  standard error it is 64%. The README's rehearsal said 67–75%.
- The interval's upper end, +0.26, rules out more than about six in ten listeners
  shifting their bodies. It rules out nothing about glances.
- "A third or more is ruled out" holds for the plain figure. Beyond background
  patches the upper end is +0.35, or 42%.

The painted head turn slides a soft disc at the bird's highest dark point. In the
six I looked at it landed on the head four or five times, so this is a rough
guide. It is probably generous, because it uses the largest bird.

## 5. Placebo time

The same sum on windows that end before the call should give nothing.

| Held-out | Listeners | All birds |
|---|---:|---:|
| After the call (the real test) | +0.094 (−0.075 to +0.267) | +0.101 (+0.002 to +0.203) |
| −0.9 to −0.4 s, against −1.9 to −1.0 s | **+0.171** (−0.014 to +0.360) | +0.108 (−0.003 to +0.220) |
| −1.1 to −0.3 s, against −1.9 to −1.2 s | +0.152 (−0.042 to +0.341) | +0.104 (−0.012 to +0.218) |
| −0.6 to −0.3 s, against −1.5 to −0.7 s | +0.029 (−0.145 to +0.198) | +0.026 (−0.074 to +0.128) |

Two of the three are as large as the real result. Either the birds were already
stirring before the call or this is the size of the noise. In both cases +10%
after the call is not a hint of a reaction.

**The American Crow lead does not survive this.** Explored as +0.190 (+0.050 to
+0.341), it is +0.146 (−0.023 to +0.316) against American Crows' own quiet
moments and lone callers, and the same sum before the call gives **+0.237**
(+0.043 to +0.428).

## 6. Looking at the events

I drew 40 events, one a person, from the 70 people the author had not looked at,
with each bird from 1 s before the call to 0.9 s after it.

- **38 of 40 show two separate corvids** in two boxes. In one the second "bird" is
  food on a drive. One is too blurred to be sure.
- **No second bird was a duplicate track** of the first.
- 4 of 103 boxes held no corvid: a pigeon, food, roof, and paving a crow had left.
- In 11 of 40 a second crow is inside one bird's rectangle, so a caller's movement
  can be counted as its neighbour's. In 6 of 40 a bird is only passing through,
  and its rectangle is empty for most of the five seconds.
- In one, a caption appears over the birds just before the call.

Of 30 spectrograms, 29 show a corvid call at the marked time and one a single
click. **Four of the 30 have an earlier call inside the "three quiet seconds"**,
two of them plain to see. Keeping only calls 15 dB or more above the quiet gives
+0.102 (−0.120 to +0.321, 37 people).

## 7. Things that were fine

- **Copies and leakage.** All 394 kept calls compared wave against wave: one
  missed repost between two people (match 0.64), both in development. Nobody is
  in both halves.
- **Sound against picture.** Over 237 clips the two streams start a median of 0.02 s
  apart. In 22 clips it is over 0.05 s, and the worst is 0.25 s.
- **A quiet spell before the call.** In the same clips, birds were not stiller than
  usual before a call (+0.016, standard error 0.063), so the ratio is not raised
  by a low start.

## What should be believed

The rule's word is "null", and it was applied honestly. As an answer to "do other
crows react", it is **underpowered for anything short of listeners moving their
bodies**. There is no positive lead left in this data worth carrying forward.
