# 0348 · Can a model guess where a crow was recorded?

**Yes, better than a coin, and not well enough to show anyone.** From one
recording's measured calls a model says West or East correctly 69% of the
time on recordists it never saw (95% interval 67% to 71%, chance 50%). Given
everything one recordist uploaded it is 72%, and from a single caw 65%. It
holds when learned in one archive and scored in the other, and a stranger's
calls mixed into a recording give away nothing about where that recording
was made, so it is reading the crow. The bar set in advance for putting it in
front of a visitor was 75% from one recording. It does not reach it.

[Plan](PLAN.md) · [Results](results.json) · [After the plan](exploratory.json)

Ben asked whether we have a model that can guess region, or whether it
differs too much from state to state. Until now every accent experiment ran
the other way, from the place to the voice.

Not audited: one session wrote and ran this.

## What was guessed, and how well

A logistic regression on 0331's seven measures per recording, conditions
removed. Five folds with a recordist's recordings all in one. Balanced
accuracy: the share right in each class, averaged over classes, each
recordist weighing the same. 8,759 recordings, 3,061 recordists, 62,920
single calls.

| Guess | Chance | One call | One recording | One recordist |
|---|---:|---:|---:|---:|
| West or East | 50% | 65.0% (63.6–66.3) | **69.2%** (67.4–71.0) | 72.3% (70.3–74.2) |
| West, East or the Northwest coast | 33% | 51.8% (50.2–53.3) | 56.3% (54.2–58.4) | 60.4% (58.0–62.6) |
| Which of 0344's six pieces | 17% | 28.2% (27.1–29.4) | 31.6% (30.0–33.2) | 35.1% (33.3–36.9) |

A western recordist picked at random scores more western than an eastern one
76% of the time (74 to 78). Pitch alone gives 68%, which is 0326's 69% again.

Gradient boosting on the same measures does no better (68.9%, 58.0%, 30.9%
from one recording), so there is nothing here that a straight line misses.

Who gets guessed right, one recordist one vote:

| Six pieces, by the states most of their recordists are in | Guessed right |
|---|---:|
| Washington, British Columbia, Oregon | 57% |
| Virginia, North Carolina, Maryland | 43% |
| California, Colorado, Alberta | 41% |
| Florida, Georgia | 28% |
| Ontario, Texas, New York | 21% |
| Québec, Vermont, Maine | 21% |

The Northwest coast is the one place a model can pick out, as its rough
voice in 0345 said it would be. The far Northeast and the broad middle of the
East are guessed barely above the 17% of chance.

## Is it the crow or the recording?

| Check | West or East from one recording |
|---|---:|
| Labels dealt among recordists at random | 50.3% (48.5–52.2) |
| Measures as measured, conditions left in | 68.6% (66.7–70.3) |
| Learned on people only in archive A, scored on people only in B | 67.7% (64.3–71.0) |
| Learned on B, scored on A | 68.2% (66.0–70.3) |
| **The recording's conditions alone, no call at all** | **62.1%** (60.2–63.9) |

The last row is the warning. Without hearing a crow, the spectrum of a
recording's background says West or East 62% of the time, and for the six
pieces the conditions alone score 29.4% against the calls' 31.6%. Season
adds a little (53%); hour, level and file format add nothing. A model given
whole clips would have that to read.

The measures used here do not carry it. Each recording has twins: a
stranger's calls, from more than 500 km away, mixed into its own background
and measured the same way. Scored by the model that never saw the host:

| Twins | In western / eastern backgrounds | Western background scores more western |
|---|---:|---:|
| Donors all western | 527 / 3,635 | 48.7% (45.0–52.6) |
| Donors all eastern | 3,324 / 14,071 | 50.0% (47.5–52.4) |

Both are chance. The same twins give away their donor's side as well as real
calls give away their own (73.9% against 73.8%, one row at a time), so the
voice survives the mixing and the background does not come along. Without
holding the donor's side fixed the figure is 46.9% (44.3–49.5), under chance
for the reason added to the plan before the run: a western host draws
eastern donors more often.

**Xeno-canto**, left out of everything: 123 recordings by 12 western and 34
eastern recordists found in neither archive. One recording 81% (70 to 91),
one recordist 89% (77 to 97). It agrees, and with twelve western people it
cannot say more than that. I do not know why it is higher.

## State by state

Share of each state's recordists that the model calls western, for states
with 20 or more.

| On the western side | Recordists | Called western |
|---|---:|---:|
| British Columbia (the part filed with the West) | 22 | 77% |
| California | 292 | 75% |
| Colorado | 84 | 75% |
| New Mexico | 40 | 75% |
| Arizona | 23 | 74% |
| Utah | 22 | 68% |
| Alberta | 54 | 65% |

| On the eastern side | Recordists | Called western |
|---|---:|---:|
| Nova Scotia | 36 | 58% |
| Maine | 39 | 49% |
| Québec | 95 | 43% |
| Vermont | 56 | 39% |
| Wisconsin | 52 | 39% |
| Massachusetts | 102 | 33% |
| Ontario | 185 | 32% |
| Florida | 210 | 31% |
| Texas | 160 | 31% |
| New York | 135 | 27% |
| North Carolina | 87 | 25% |
| Pennsylvania | 116 | 20% |
| Virginia | 97 | 17% |
| Michigan | 59 | 15% |
| Kentucky | 25 | 8% |

The other fourteen eastern states are in `results.json`.

Western states do not differ from each other: their averages spread no more
than they would with recordists dealt among them at random (0.015 against
0.016, p = 0.57, 7 states). Eastern states do (0.038 against 0.020,
p = 0.0005, 29 states), and the pattern is 0344's: the far Northeast, which
calls lower than the rest of the East, is taken for the West four to six
times in ten. So the answer to "does it differ too much state to state" is no in the
West and yes in the East, and where it does it is the patches already on the
map and not noise.

## What the guess leans on

Not planned. Each measure alone, West or East from one recording: pitch 63%,
harmonic contrast 59%, length 53%, pitch rise 53%, spacing 53%, pitch fall
and peak position at chance. Taking one out of the full model costs most for
pitch (down to 63%) and pitch rise (65%). Lower and rougher is what reads as
western. Pitch rise is worth little alone and matters beside pitch, which I
have not tried to explain.

## What this does and does not show

It shows that where a crow was recorded is in its measured voice, at the
size 0326 to 0345 implied: enough to rank two recordists three times in four,
not enough to place one clip.

It does not show that a better model could not do it. These are seven
numbers per call. A model that hears the audio would have more to go on, and
would also have the background, which on its own is worth 62%. That
experiment needs the twins at its centre and is not this one.

It does not show anything about one bird. A recordist is not a crow.

My guesses before the run were 62 to 68% from one recording, 68 to 74% from
a recordist, 45 to 55% for three sides and 25 to 30% for six pieces. Three of
the four came in a point or two above the range.

## What changed

- **No "guess where this crow is from" on the site.** 69% from one clip
  tells three visitors in ten the wrong side of the continent, and the bar
  was 75%. Decided before looking.
- **Any later model that hears whole clips has to pass the twins before it
  says anything about place.** The background alone is worth 62%, so a
  spectrogram model scoring 80% would prove nothing without them.
- **Where region matters to an analysis, use where the recording was made
  and use the six pieces.** A guess is wrong too often to stand in for it,
  and West against East files the far Northeast with the wrong side about
  half the time.
- Nothing on the promo site changes. The Findings page could carry this as a
  lead under the accents, and has not been given it.
